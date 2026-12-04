"""Unit tests for SpecTrial's deterministic gates, packager, and diff-scoped mutation engine."""

from __future__ import annotations

from pathlib import Path

from spectrial.leakage import check_instruction_leakage
from spectrial.models import (
    FeatureCandidate,
    HarborTrialSummary,
    LeakageReport,
    ModuleSummary,
    RepoIntel,
    ValidationCertificate,
)
from spectrial.mutation import parse_changed_lines
from spectrial.packager import build_harbor_package
from spectrial.quality_gate import validate_candidate


def _sample_intel() -> RepoIntel:
    return RepoIntel(
        repo_url="https://github.com/pallets/click.git",
        tag="8.5.1",
        base_commit="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
        modules=[ModuleSummary(path="src/click/core.py", classes=["Command", "Group"], public_functions=[])],
        test_files=["tests/test_basic.py"],
        all_public_symbols=["Command", "Group", "Option"],
    )


def test_leakage_blocks_private_symbols_and_test_names():
    bad = "Implement _resolve_alias in line 1420 so test_alias_works passes."
    rep = check_instruction_leakage(bad)
    assert not rep.passed
    assert len(rep.violations) >= 3

    good = "Add an `aliases` parameter to `Group.command` supporting alternate command names."
    assert check_instruction_leakage(good).passed


def test_leakage_blocks_added_patch_private_helper():
    patch = "+def _secret_helper(x):\n+    return x\n"
    instr = "Use _secret_helper to normalize command names."
    rep = check_instruction_leakage(instr, solution_patch=patch)
    assert not rep.passed


def test_quality_gate_rejects_bugfix_existing_symbol_and_duplicate():
    intel = _sample_intel()
    bugfix = FeatureCandidate(
        slug="fix-crash",
        title="Fix bug in option parser",
        category="parsing",
        target_modules=["src/click/parser.py"],
        behavioral_summary="Fix crash when option is empty.",
        acceptance_criteria=["a", "b", "c"],
        is_bug_fix=True,
    )
    ok, reasons = validate_candidate(bugfix, intel, [])
    assert not ok
    assert any("bug fix" in r.lower() for r in reasons)

    existing_sym = FeatureCandidate(
        slug="readd-group",
        title="Add Group class",
        category="core",
        target_modules=["src/click/core.py"],
        behavioral_summary="Add a Group class to core.",
        acceptance_criteria=["a", "b", "c"],
        new_public_symbols=["Group"],
    )
    ok_sym, reasons_sym = validate_candidate(existing_sym, intel, [])
    assert not ok_sym
    assert any("already exists" in r.lower() for r in reasons_sym)

    c1 = FeatureCandidate(
        slug="cmd-aliases",
        title="Command aliases on Group",
        category="routing",
        target_modules=["src/click/core.py"],
        behavioral_summary="Support alternate command names in Group.",
        acceptance_criteria=["a", "b", "c"],
    )
    assert validate_candidate(c1, intel, [])[0]

    c2 = FeatureCandidate(
        slug="cmd-aliases-2",
        title="Group alias lookup",
        category="routing",
        target_modules=["src/click/core.py"],
        behavioral_summary="Support alternate command names in Group.",
        acceptance_criteria=["a", "b", "c"],
    )
    ok2, reasons2 = validate_candidate(c2, intel, [c1])
    assert not ok2
    assert any("category" in r.lower() for r in reasons2)


def test_parse_changed_lines_extracts_src_click_lines():
    patch = """diff --git a/src/click/core.py b/src/click/core.py
--- a/src/click/core.py
+++ b/src/click/core.py
@@ -10,2 +10,4 @@
 existing
+added_one
+added_two
 existing2
"""
    changed = parse_changed_lines(patch)
    assert changed == {"src/click/core.py": {11, 12}}


def test_build_harbor_package_writes_all_required_files(tmp_path: Path):
    task_dir = build_harbor_package(
        task_dir=tmp_path / "demo-task",
        task_id="demo-task",
        instruction_md="# Demo",
        solution_patch="diff --git a/x b/x\n",
        feature_test_filename="test_feature_demo.py",
        feature_test_code="def test_x(): pass\n",
        fail_to_pass_nodeids=["tests/test_feature_demo.py::test_x"],
        pass_to_pass_targets=["tests/test_basic.py"],
    )
    for rel in [
        "task.toml",
        "instruction.md",
        "environment/Dockerfile",
        "solution/solve.sh",
        "solution/solution.patch",
        "tests/test.sh",
        "tests/fail_to_pass.json",
        "tests/pass_to_pass.json",
        "tests/test_feature_demo.py",
    ]:
        assert (task_dir / rel).exists(), f"Missing {rel}"


def test_validation_certificate_tracks_rejection_state():
    cert = ValidationCertificate(
        task_id="bad-task",
        repo="pallets/click",
        base_commit="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
        harbor_version="0.25.0",
        status="REJECTED",
        rejection_reasons=["nop check failed: reward=1.0"],
        nop_check=HarborTrialSummary(
            agent="nop", reward=1.0, exceptions=0, result_path="out/result.json"
        ),
        leakage_report=LeakageReport(passed=True),
    )
    assert cert.status == "REJECTED"
    assert cert.nop_check.reward == 1.0


def test_alternative_mode_never_sees_feature_tests(tmp_path: Path, monkeypatch):
    from spectrial import authoring

    repo = tmp_path / "click"
    (repo / "src" / "click").mkdir(parents=True)
    (repo / "tests").mkdir(parents=True)
    (repo / "src" / "click" / "core.py").write_text("x = 1\n", encoding="utf-8")
    (repo / "tests" / "test_basic.py").write_text("def test_ok(): assert True\n", encoding="utf-8")
    __import__("subprocess").run(["git", "-C", str(repo), "init", "-q"], check=True)
    __import__("subprocess").run(["git", "-C", str(repo), "add", "."], check=True)
    __import__("subprocess").run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"],
        check=True,
    )

    seen_prompts: list[str] = []

    def fake_complete(system_prompt: str, user_prompt: str, **kwargs) -> str:
        seen_prompts.append(user_prompt)
        return '[{"file": "src/click/core.py", "target": "x = 1", "replacement": "x = 2"}]'

    monkeypatch.setattr(authoring, "complete_text", fake_complete)
    diff = authoring.synthesize_patch_with_repair(
        instruction_md="Change x to 2.",
        target_modules=["src/click/core.py"],
        repo_dir=repo,
        feature_test_filename="test_feature_secret.py",
        feature_test_code="SECRET_TEST_SENTINEL = 'do_not_leak'",
        alternative_mode=True,
    )
    assert "x = 2" in diff
    assert all("SECRET_TEST_SENTINEL" not in p for p in seen_prompts)


def test_failure_classification_handles_provider_model_quality_and_synthesis():
    from spectrial.cli import _classify_failure

    assert _classify_failure(RuntimeError("litellm.RateLimitError: 429 Too Many Requests")) == "PROVIDER_ERROR"
    assert _classify_failure(RuntimeError("503 Service Unavailable UNAVAILABLE")) == "PROVIDER_ERROR"
    assert _classify_failure(RuntimeError("Generated instruction.md failed leakage check: ['_priv']")) == "QUALITY_FAILURE"
    assert _classify_failure(RuntimeError("Feature tests unexpectedly PASSED on untouched baseline!")) == "QUALITY_FAILURE"
    assert _classify_failure(RuntimeError("Failed to synthesize passing patch after 4 attempts:\nEdit application error: missing")) == "MODEL_FAILURE"
    assert _classify_failure(RuntimeError("Failed to synthesize passing patch after 4 attempts:\nFAILED tests/test_x.py (exit 503)")) == "SYNTHESIS_FAILURE"
    assert _classify_failure(RuntimeError("Generated tests failed collection")) == "TEST_FAILURE"


def test_ensure_clean_checkout_refuses_source_root(tmp_path: Path):
    import pytest
    from spectrial.repo_intel import ensure_clean_checkout

    root = Path(__file__).resolve().parent.parent
    with pytest.raises(RuntimeError, match="Refusing to run destructive git clean"):
        ensure_clean_checkout(root)

    # Refuse unowned existing repo without .spectrial_scratch marker
    unowned = tmp_path / "click"
    (unowned / ".git").mkdir(parents=True)
    with pytest.raises(RuntimeError, match="unowned repository"):
        ensure_clean_checkout(tmp_path)


def test_leakage_catches_dunder_secrets_and_diff_headers():
    assert not check_instruction_leakage("Call __secret_fn to patch.").passed
    assert not check_instruction_leakage("--- a/src/click/core.py\n+++ b/src/click/core.py").passed
