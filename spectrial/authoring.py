"""Test-first, blind tri-partite task authoring using LLM + deterministic checks."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from spectrial.leakage import check_instruction_leakage
from spectrial.llm import complete_text
from spectrial.models import FeatureCandidate, RepoIntel
from spectrial.quality_gate import validate_candidate


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z0-9_-]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
    return text.strip()


def propose_candidates(intel: RepoIntel, count: int = 8) -> list[FeatureCandidate]:
    """Ask LLM to propose novel, orthogonal feature candidates for Click."""
    system = (
        "You are a senior Python library architect designing genuinely new, "
        "non-trivial feature-development tasks for pallets/click 8.5.1. "
        "Bug fixes are strictly forbidden. Return ONLY a JSON array of objects."
    )
    compact_modules = [
        {
            "path": m.path,
            "classes": m.classes[:15],
            "functions": m.public_functions[:15],
        }
        for m in intel.modules
    ]
    user = (
        f"Repository: pallets/click (tag {intel.tag}, commit {intel.base_commit}).\n"
        f"Module summary:\n{json.dumps(compact_modules, indent=2)}\n\n"
        f"Propose {count} distinct, non-overlapping feature-development tasks, "
        "each in a DIFFERENT category (e.g. 'types', 'formatting', 'parsing', "
        "'exceptions', 'utils', 'shell-completion', 'termui', 'context'). "
        "Prefer crisp, self-contained features in bounded modules "
        "(such as `src/click/types.py`, `src/click/formatting.py`, `src/click/parser.py`, "
        "`src/click/exceptions.py`, `src/click/utils.py`) rather than sprawling multi-module redesigns. "
        "Each object MUST have keys: slug, title, category, target_modules, "
        "behavioral_summary, acceptance_criteria (list of >=3 strings), "
        "non_goals (list of strings), new_public_symbols (list of strings), is_bug_fix (false)."
    )
    raw = _strip_code_fences(complete_text(system, user))
    data = json.loads(raw)
    return [FeatureCandidate.model_validate(item) for item in data]


def select_diverse_candidates(
    candidates: list[FeatureCandidate],
    intel: RepoIntel,
    target_count: int = 5,
) -> list[FeatureCandidate]:
    """Filter candidates through deterministic novelty and diversity gates."""
    accepted: list[FeatureCandidate] = []
    for cand in candidates:
        ok, _ = validate_candidate(cand, intel, accepted)
        if ok:
            accepted.append(cand)
            if len(accepted) >= target_count:
                break
    return accepted


def generate_instruction_md(candidate: FeatureCandidate) -> str:
    """Generate strict black-box instruction.md (no private symbols or solution hints)."""
    system = (
        "Write a clear, self-contained engineering specification (instruction.md) "
        "for a coding agent working on pallets/click. "
        "Describe ONLY observable CLI/API behavior, edge cases, and error types. "
        "NEVER mention private helper names (starting with _), file line numbers, "
        "test function names, or implementation internals."
    )
    user = (
        f"Feature specification:\n{candidate.model_dump_json(indent=2)}\n\n"
        "Write instruction.md in clean Markdown."
    )
    md = _strip_code_fences(complete_text(system, user))
    leak = check_instruction_leakage(md)
    if not leak.passed:
        raise RuntimeError(f"Generated instruction.md failed leakage check: {leak.violations}")
    return md


def generate_feature_tests(
    candidate: FeatureCandidate,
    instruction_md: str,
    repo_dir: Path,
) -> tuple[str, str, list[str]]:
    """Test-first authoring: generate isolated pytest (+ Hypothesis) suite blind to any solution."""
    system = (
        "You are an independent QA engineer writing black-box pytest tests for pallets/click. "
        "You ONLY see the specification (instruction.md). Write thorough tests using "
        "click.testing.CliRunner, pytest, and hypothesis (where invariants apply). "
        "Return ONLY valid Python code for tests/test_feature_<slug>.py."
    )
    user = (
        f"Specification:\n{instruction_md}\n\n"
        "Requirements:\n"
        "- Import ONLY existing top-level modules (`import click`, `from click.testing import CliRunner`). "
        "NEVER do `from click.types import NewSymbol` at module top-level (or pytest collection will crash with ImportError on the unpatched baseline); "
        "access new symbols via `click.<NewSymbol>` INSIDE test functions.\n"
        "- Do NOT inspect private attributes (starting with _).\n"
        "- Only use real Click 8.5.1 public symbols (for example, `click.exceptions.Exit`, NOT `click.Exit`).\n"
        "- Include at least 5 distinct test functions covering happy paths, edge cases, and errors.\n"
        "- Avoid substring-collision assertions (e.g., never assert `'st' not in output` when `'status'` is expected in output; use exact equality or line-level checks).\n"
    )
    test_code = _strip_code_fences(complete_text(system, user))
    filename = f"test_feature_{candidate.slug.replace('-', '_')}.py"

    # Verify tests collect and FAIL on untouched baseline
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "click"
        shutil.copytree(repo_dir, work, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        test_path = work / "tests" / filename
        test_path.write_text(test_code, encoding="utf-8")

        collect = subprocess.run(
            [sys.executable, "-m", "pytest", "--collect-only", "-q", str(test_path)],
            cwd=str(work),
            env={**os.environ, "PYTHONPATH": str(work / "src")},
            capture_output=True,
            text=True,
        )
        if collect.returncode != 0:
            raise RuntimeError(f"Generated tests failed collection:\n{collect.stdout}\n{collect.stderr}")

        nodeids = [
            line.strip()
            for line in collect.stdout.splitlines()
            if line.strip().startswith("tests/")
        ]
        if len(nodeids) < 5:
            raise RuntimeError(f"Expected >= 5 feature tests, collected {len(nodeids)}.")

        baseline_run = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", str(test_path)],
            cwd=str(work),
            env={**os.environ, "PYTHONPATH": str(work / "src")},
            capture_output=True,
            text=True,
        )
        combined = f"{baseline_run.stdout}\n{baseline_run.stderr}"
        for bad_err in ("SyntaxError", "IndentationError", "INTERNALERROR"):
            if bad_err in combined:
                raise RuntimeError(f"Feature test failed on baseline due to {bad_err}, not missing feature.")
        if baseline_run.returncode == 0:
            raise RuntimeError("Feature tests unexpectedly PASSED on untouched baseline!")

        # Enforce that EVERY individual feature test fails on baseline (no partial nop passes)
        for nid in nodeids:
            single = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", nid],
                cwd=str(work),
                env={**os.environ, "PYTHONPATH": str(work / "src")},
                capture_output=True,
                text=True,
            )
            if single.returncode == 0:
                raise RuntimeError(f"Feature test {nid} unexpectedly PASSED on untouched baseline!")
            if single.returncode not in (1,):
                raise RuntimeError(f"Feature test {nid} errored (rc={single.returncode}) on baseline instead of failing cleanly.")

    return filename, test_code, nodeids


def synthesize_patch_with_repair(
    instruction_md: str,
    target_modules: list[str],
    repo_dir: Path,
    feature_test_filename: str,
    feature_test_code: str,
    alternative_mode: bool = False,
    max_attempts: int = 4,
) -> str:
    """Generate an implementation patch and repair it against pytest in an isolated worktree."""
    role = (
        "independent alternative implementer (avoid copying obvious patterns; use a clean alternative internal design)"
        if alternative_mode
        else "senior Click maintainer"
    )
    system = (
        f"You are a {role} implementing a feature in pallets/click 8.5.1. "
        "Return a JSON array of targeted search-and-replace edits:\n"
        '[{"file": "src/click/core.py", "target": "exact existing lines", "replacement": "new lines"}]\n'
        "Rules:\n"
        "- Each 'target' MUST match an exact unique substring in the file.\n"
        "- Keep edits minimal and surgical; do NOT output whole files.\n"
        "- Return ONLY valid JSON."
    )

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "click"
        shutil.copytree(repo_dir, work, ignore=shutil.ignore_patterns("__pycache__"))
        test_path = work / "tests" / feature_test_filename
        # Alternative implementer must be strictly blind to feature tests.
        if not alternative_mode:
            test_path.write_text(feature_test_code, encoding="utf-8")

        effective_modules = list(dict.fromkeys([*target_modules, "src/click/__init__.py"]))
        module_contents = {
            m: (work / m).read_text(encoding="utf-8")
            for m in effective_modules
            if (work / m).exists()
        }

        last_err = ""
        for attempt in range(1, max_attempts + 1):
            prompt = (
                f"Specification:\n{instruction_md}\n\n"
                "Note: Only modify `src/click/__init__.py` if the specification requires exposing a new top-level `click.<Symbol>` export; keep all core implementation in the target module.\n\n"
                f"Target module contents:\n{json.dumps(module_contents)}\n\n"
            )
            if last_err:
                prompt += f"Previous attempt {attempt - 1} failed with:\n{last_err[:3000]}\nFix the edits.\n"

            raw = _strip_code_fences(complete_text(system, prompt, temperature=0.3 if alternative_mode else 0.1))
            try:
                edits = json.loads(raw)
                if not isinstance(edits, list) or not edits:
                    raise ValueError("Expected a non-empty JSON list of edits.")
                for edit in edits:
                    rel = edit["file"]
                    target = edit["target"]
                    replacement = edit["replacement"]
                    p = work / rel
                    if not p.exists():
                        raise ValueError(f"Target file does not exist: {rel}")
                    text = p.read_text(encoding="utf-8")
                    if target not in text:
                        raise ValueError(f"Target snippet not found in {rel}: {target[:120]!r}")
                    p.write_text(text.replace(target, replacement, 1), encoding="utf-8")
            except Exception as exc:
                last_err = f"Edit application error: {exc}"
                subprocess.run(["git", "-C", str(work), "checkout", "--", "src/"], check=True)
                continue

            pytest_targets = (
                ["tests/test_basic.py"]
                if alternative_mode
                else [str(test_path), "tests/test_basic.py"]
            )
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", *pytest_targets],
                cwd=str(work),
                env={**os.environ, "PYTHONPATH": str(work / "src")},
                capture_output=True,
                text=True,
            )
            if proc.returncode == 0:
                test_path.unlink(missing_ok=True)
                diff = subprocess.check_output(
                    ["git", "-C", str(work), "diff", "src/"], text=True
                )
                if not diff.strip():
                    raise RuntimeError("Generated patch produced an empty git diff.")
                return diff

            last_err = f"{proc.stdout}\n{proc.stderr}"
            # Reset src/ before retry
            subprocess.run(["git", "-C", str(work), "checkout", "--", "src/"], check=True)

        raise RuntimeError(f"Failed to synthesize passing patch after {max_attempts} attempts:\n{last_err[:2000]}")
