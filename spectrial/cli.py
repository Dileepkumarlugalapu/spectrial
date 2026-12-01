"""SpecTrial CLI: End-to-end Coding Task Factory for Harbor 0.25.x."""

from __future__ import annotations

import json
from pathlib import Path

from dotenv import load_dotenv
import typer
from rich.console import Console
from rich.table import Table

load_dotenv()

from spectrial.authoring import (
    generate_feature_tests,
    generate_instruction_md,
    propose_candidates,
    select_diverse_candidates,
    synthesize_patch_with_repair,
)
from spectrial.leakage import check_instruction_leakage
from spectrial.models import ValidationCertificate
from spectrial.mutation import run_diff_scoped_mutations
from spectrial.packager import build_harbor_package
from spectrial.repo_intel import (
    CLICK_PINNED_COMMIT,
    ensure_clean_checkout,
    extract_repo_intel,
)
from spectrial.validator import (
    get_harbor_version,
    run_blind_convergence_check,
    run_harbor_trial,
)

app = typer.Typer(no_args_is_help=True, help="SpecTrial: Evidence-driven Coding Task Factory")
console = Console()


@app.command("ping-llm")
def ping_llm() -> None:
    """Verify configured LLM API key and model connectivity before task generation."""
    from spectrial.llm import complete_text, detect_model

    model = detect_model()
    reply = complete_text(
        system_prompt="Reply with exactly one word: PONG",
        user_prompt="PING",
        model=model,
        temperature=0.0,
    )
    console.print(f"[green]LLM OK[/green] ({model}): {reply.strip()}")


@app.command()
def intel(
    workspace: Path = typer.Option(Path("./work"), help="Working directory for repo checkout"),
    out: Path = typer.Option(Path("./work/repo_intel.json"), help="Output JSON path"),
) -> None:
    """Stage 1: Clone/verify Click 8.5.1 and extract deterministic AST repo intelligence."""
    repo_dir = ensure_clean_checkout(workspace)
    data = extract_repo_intel(repo_dir)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(data.model_dump_json(indent=2), encoding="utf-8")
    console.print(
        f"[green]Verified[/green] Click @ {data.base_commit}: "
        f"{len(data.modules)} modules, {len(data.test_files)} test files -> {out}"
    )


def _classify_failure(exc: Exception) -> str:
    msg = str(exc)
    if any(k in msg for k in ("leakage check", "Expected >= 5", "unexpectedly PASSED", "errored (rc=")):
        return "QUALITY_FAILURE"
    if "Failed to synthesize passing patch" in msg:
        if any(k in msg for k in ("JSONDecodeError", "Edit application error", "empty git diff")):
            return "MODEL_FAILURE"
        return "SYNTHESIS_FAILURE"
    if any(
        k in msg
        for k in (
            "RateLimitError",
            "ServiceUnavailableError",
            "APIConnectionError",
            "NotFoundError",
            "429",
            "503",
            "UNAVAILABLE",
        )
    ):
        return "PROVIDER_ERROR"
    if any(k in msg for k in ("JSONDecodeError", "Edit application error", "empty git diff")):
        return "MODEL_FAILURE"
    return "TEST_FAILURE"


@app.command()
def generate(
    workspace: Path = typer.Option(Path("./work"), help="Working directory"),
    output_dir: Path = typer.Option(Path("./tasks"), help="Generated Harbor tasks directory"),
    count: int = typer.Option(5, help="Target number of VERIFIED tasks in output_dir"),
    exclude_slug: list[str] = typer.Option([], help="Slugs to exclude (e.g. already verified elsewhere)"),
    with_blind_convergence: bool = typer.Option(True, help="Synthesize blind alternative impl"),
    with_mutation: bool = typer.Option(True, help="Run diff-scoped AST mutation testing"),
    repeat_oracle: int = typer.Option(2, help="Number of Harbor oracle repeatability runs"),
) -> None:
    """Run the full SpecTrial pipeline: Intel -> Test-First -> Harbor -> Falsification -> Certificates."""
    repo_dir = ensure_clean_checkout(workspace)
    repo_intel = extract_repo_intel(repo_dir)
    harbor_ver = get_harbor_version()

    # Load any already-VERIFIED tasks in output_dir so they remain immutable
    certs: list[ValidationCertificate] = []
    existing_slugs: set[str] = set(exclude_slug)
    if output_dir.exists():
        for cert_path in sorted(output_dir.glob("*/validation_certificate.json")):
            existing_cert = ValidationCertificate.model_validate_json(cert_path.read_text(encoding="utf-8"))
            if existing_cert.status == "VERIFIED":
                certs.append(existing_cert)
                existing_slugs.add(existing_cert.task_id)

    needed = max(0, count - len(certs))
    if needed == 0:
        console.print(f"[green]Already have {len(certs)}/{count} VERIFIED tasks in {output_dir}.[/green]")
        return

    console.print(f"[bold]Proposing candidates for Click @ {CLICK_PINNED_COMMIT[:10]} (need {needed} more)...[/bold]")
    raw_candidates = propose_candidates(repo_intel, count=max(needed * 3, 10))
    filtered = [c for c in raw_candidates if c.slug not in existing_slugs]
    selected = select_diverse_candidates(filtered, repo_intel, target_count=max(needed * 2 + 2, 8))
    if not selected:
        raise typer.BadParameter("No new diverse candidates passed initial quality gate.")

    p2p_targets = ["tests"]
    failures: list[dict[str, str]] = []

    for cand in selected:
        if sum(1 for c in certs if c.status == "VERIFIED") >= count:
            break
        console.print(f"\n[cyan]=== Building & Certifying: {cand.slug} ===[/cyan]")
        try:
            instruction_md = generate_instruction_md(cand)
            feat_file, feat_code, f2p_nodeids = generate_feature_tests(cand, instruction_md, repo_dir)
            sol_patch = synthesize_patch_with_repair(
                instruction_md, cand.target_modules, repo_dir, feat_file, feat_code, alternative_mode=False
            )
        except Exception as exc:
            fclass = _classify_failure(exc)
            failures.append({"slug": cand.slug, "failure_class": fclass, "reason": str(exc)[:400]})
            console.print(f"[red]Rejected {cand.slug} [{fclass}]:[/red] {str(exc)[:240]}")
            continue
        leak = check_instruction_leakage(instruction_md, sol_patch)

        task_dir = output_dir / cand.slug
        build_harbor_package(
            task_dir=task_dir,
            task_id=cand.slug,
            instruction_md=instruction_md,
            solution_patch=sol_patch,
            feature_test_filename=feat_file,
            feature_test_code=feat_code,
            fail_to_pass_nodeids=f2p_nodeids,
            pass_to_pass_targets=p2p_targets,
        )

        # Harbor nop + oracle (x repeat_oracle)
        harbor_out = workspace / "harbor_runs" / cand.slug
        nop_res = run_harbor_trial(task_dir, "nop", harbor_out / "nop", delete_container=True)
        oracle_runs = [
            run_harbor_trial(task_dir, "oracle", harbor_out / f"oracle_{i+1}", delete_container=True)
            for i in range(repeat_oracle)
        ]

        alt_reward: float | None = None
        if with_blind_convergence:
            alt_patch = synthesize_patch_with_repair(
                instruction_md, cand.target_modules, repo_dir, feat_file, feat_code, alternative_mode=True
            )
            alt_reward = run_blind_convergence_check(task_dir, alt_patch, harbor_out / "alt")

        mut_report = (
            run_diff_scoped_mutations(repo_dir, sol_patch, task_dir / "tests" / feat_file)
            if with_mutation
            else None
        )

        rejections: list[str] = []
        if not leak.passed:
            rejections.extend(leak.violations)
        if len(f2p_nodeids) < 5:
            rejections.append(f"Too few fail_to_pass tests: {len(f2p_nodeids)} < 5")
        if nop_res.reward != 0.0 or nop_res.exceptions > 0:
            rejections.append(f"nop check failed: reward={nop_res.reward}, exc={nop_res.exceptions}")
        if len(oracle_runs) < 2:
            rejections.append(f"Insufficient oracle repeatability runs: {len(oracle_runs)} < 2")
        for idx, orun in enumerate(oracle_runs, 1):
            if orun.reward != 1.0 or orun.exceptions > 0:
                rejections.append(f"oracle run {idx} failed: reward={orun.reward}, exc={orun.exceptions}")
        if alt_reward is None:
            rejections.append("Blind convergence check was skipped or failed to produce a reward.")
        if mut_report is None or mut_report.total_mutants == 0:
            rejections.append("Mutation check was skipped or produced 0 diff-scoped mutants.")

        cert = ValidationCertificate(
            task_id=cand.slug,
            repo="pallets/click",
            base_commit=CLICK_PINNED_COMMIT,
            harbor_version=harbor_ver,
            status="VERIFIED" if not rejections else "REJECTED",
            rejection_reasons=rejections,
            nop_check=nop_res,
            oracle_runs=oracle_runs,
            blind_convergence_reward=alt_reward,
            leakage_report=leak,
            mutation_report=mut_report,
            fail_to_pass_count=len(f2p_nodeids),
            pass_to_pass_count=len(p2p_targets),
        )
        (task_dir / "validation_certificate.json").write_text(
            cert.model_dump_json(indent=2), encoding="utf-8"
        )
        certs.append(cert)

    table = Table(title="SpecTrial Validation Summary")
    table.add_column("Task")
    table.add_column("Status")
    table.add_column("NOP")
    table.add_column("Oracle (x2)")
    table.add_column("Blind Conv.")
    table.add_column("Mutant Kill")
    for c in certs:
        oracle_str = ", ".join(str(r.reward) for r in c.oracle_runs)
        mut_str = f"{c.mutation_report.kill_rate:.0%}" if c.mutation_report else "n/a"
        table.add_row(
            c.task_id,
            c.status,
            str(c.nop_check.reward if c.nop_check else None),
            oracle_str,
            str(c.blind_convergence_reward),
            mut_str,
        )
    console.print(table)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "summary_certificates.json").write_text(
        json.dumps([c.model_dump() for c in certs], indent=2), encoding="utf-8"
    )
    (output_dir / "batch_failures.json").write_text(
        json.dumps(failures, indent=2), encoding="utf-8"
    )


@app.command("verify-portfolio")
def verify_portfolio(
    tasks_dir: Path = typer.Option(Path("./tasks_portfolio"), help="Directory of Harbor task packages"),
    workspace: Path = typer.Option(Path("./work"), help="Working directory for clean Click baseline"),
    evidence_dir: Path = typer.Option(Path("./evidence"), help="Sanitized Harbor evidence output directory"),
    repeat_oracle: int = typer.Option(2, help="Number of Harbor oracle repeatability runs"),
) -> None:
    """No-LLM deterministic validation of all shipped Harbor task packages."""
    import shutil

    repo_dir = ensure_clean_checkout(workspace)
    harbor_ver = get_harbor_version()
    certs: list[ValidationCertificate] = []

    task_dirs = sorted(p for p in tasks_dir.iterdir() if p.is_dir() and (p / "task.toml").exists())
    if not task_dirs:
        raise typer.BadParameter(f"No Harbor task packages found in {tasks_dir}")

    for task_dir in task_dirs:
        slug = task_dir.name
        console.print(f"\n[cyan]=== Verifying (No-LLM): {slug} ===[/cyan]")
        instr = (task_dir / "instruction.md").read_text(encoding="utf-8")
        sol_patch = (task_dir / "solution" / "solution.patch").read_text(encoding="utf-8")
        feat_files = list((task_dir / "tests").glob("test_feature_*.py"))
        if not feat_files:
            raise RuntimeError(f"Missing test_feature_*.py in {task_dir / 'tests'}")
        feat_file = feat_files[0]
        f2p = json.loads((task_dir / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
        p2p = json.loads((task_dir / "tests" / "pass_to_pass.json").read_text(encoding="utf-8"))

        leak = check_instruction_leakage(instr, sol_patch)
        mut_report = run_diff_scoped_mutations(repo_dir, sol_patch, feat_file)

        ev_task = evidence_dir / slug
        if ev_task.exists():
            shutil.rmtree(ev_task)

        nop_res = run_harbor_trial(task_dir, "nop", ev_task / "nop", delete_container=True)
        oracle_runs = [
            run_harbor_trial(task_dir, "oracle", ev_task / f"oracle_{i+1}", delete_container=True)
            for i in range(repeat_oracle)
        ]

        # Preserve existing blind convergence reward if previously certified
        old_cert_path = task_dir / "validation_certificate.json"
        blind_rew: float | None = None
        if old_cert_path.exists():
            old_cert = ValidationCertificate.model_validate_json(old_cert_path.read_text(encoding="utf-8"))
            blind_rew = old_cert.blind_convergence_reward

        rejections: list[str] = []
        if not leak.passed:
            rejections.extend(leak.violations)
        if len(f2p) < 5:
            rejections.append(f"Too few fail_to_pass tests: {len(f2p)} < 5")
        if nop_res.reward != 0.0 or nop_res.exceptions > 0:
            rejections.append(f"nop check failed: reward={nop_res.reward}, exc={nop_res.exceptions}")
        if len(oracle_runs) < 2:
            rejections.append(f"Insufficient oracle repeatability runs: {len(oracle_runs)} < 2")
        for idx, orun in enumerate(oracle_runs, 1):
            if orun.reward != 1.0 or orun.exceptions > 0:
                rejections.append(f"oracle run {idx} failed: reward={orun.reward}, exc={orun.exceptions}")
        if mut_report.total_mutants == 0:
            rejections.append("Mutation check produced 0 diff-scoped mutants.")

        cert = ValidationCertificate(
            task_id=slug,
            repo="pallets/click",
            base_commit=CLICK_PINNED_COMMIT,
            harbor_version=harbor_ver,
            status="VERIFIED" if not rejections else "REJECTED",
            rejection_reasons=rejections,
            nop_check=nop_res,
            oracle_runs=oracle_runs,
            blind_convergence_reward=blind_rew,
            leakage_report=leak,
            mutation_report=mut_report,
            fail_to_pass_count=len(f2p),
            pass_to_pass_count=len(p2p),
        )
        old_cert_path.write_text(cert.model_dump_json(indent=2), encoding="utf-8")
        certs.append(cert)

    table = Table(title="SpecTrial Portfolio Verification (No-LLM)")
    table.add_column("Task")
    table.add_column("Status")
    table.add_column("NOP")
    table.add_column("Oracle (x2)")
    table.add_column("Mutant Kill")
    for c in certs:
        oracle_str = ", ".join(str(r.reward) for r in c.oracle_runs)
        mut_str = f"{c.mutation_report.kill_rate:.0%}" if c.mutation_report else "n/a"
        table.add_row(
            c.task_id,
            c.status,
            str(c.nop_check.reward if c.nop_check else None),
            oracle_str,
            mut_str,
        )
    console.print(table)
    (tasks_dir / "summary_certificates.json").write_text(
        json.dumps([c.model_dump() for c in certs], indent=2), encoding="utf-8"
    )
    # Sanitize host-specific workspace paths from evidence/*.json
    cwd_str = str(Path.cwd().resolve())
    for json_file in evidence_dir.rglob("*.json"):
        txt = json_file.read_text(encoding="utf-8")
        if cwd_str in txt:
            json_file.write_text(txt.replace(cwd_str, "."), encoding="utf-8")
