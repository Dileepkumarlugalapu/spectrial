"""Anti-leakage and test-independence static checks."""

from __future__ import annotations

import re

from spectrial.models import LeakageReport

_PRIVATE_SYMBOL_RE = re.compile(r"\b_[a-zA-Z0-9_]{2,}\b")
_TEST_NAME_RE = re.compile(r"\btest_[a-zA-Z0-9_]+\b")
_DIFF_MARKER_RE = re.compile(
    r"^(@@(?:\s+-\d+|\s*$)|diff --git\s|---\s+[ab]/|\+\+\+\s+[ab]/)",
    re.MULTILINE,
)
_LINE_REF_RE = re.compile(r"\bline\s+\d{2,5}\b", re.IGNORECASE)
_ALLOWED_DUNDERS = frozenset(
    {"__init__", "__str__", "__repr__", "__call__", "__enter__", "__exit__", "__len__", "__iter__"}
)


def check_instruction_leakage(
    instruction_md: str,
    solution_patch: str | None = None,
) -> LeakageReport:
    """Verify instruction.md describes observable behavior without leaking internals."""
    violations: list[str] = []

    privs = sorted(set(_PRIVATE_SYMBOL_RE.findall(instruction_md)))
    privs = [p for p in privs if p not in _ALLOWED_DUNDERS]
    if privs:
        violations.append(f"Private identifiers in instruction.md: {privs[:8]}")

    test_refs = sorted(set(_TEST_NAME_RE.findall(instruction_md)))
    if test_refs:
        violations.append(f"Test function names leaked in instruction.md: {test_refs[:8]}")

    if _DIFF_MARKER_RE.search(instruction_md):
        violations.append("Diff/patch markers found in instruction.md")

    if _LINE_REF_RE.search(instruction_md):
        violations.append("Explicit source line-number references found in instruction.md")

    if solution_patch:
        # Check if any newly added private helper name from patch appears in instruction.md
        added_privs = set(
            re.findall(r"^\+\s*def\s+(_[a-zA-Z0-9_]+)", solution_patch, re.MULTILINE)
        )
        leaked = sorted(p for p in added_privs if p in instruction_md)
        if leaked:
            violations.append(f"Solution private helpers leaked in instruction.md: {leaked}")

    return LeakageReport(passed=len(violations) == 0, violations=violations)
