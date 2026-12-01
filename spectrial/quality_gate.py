"""Deterministic task quality, novelty, and 5-task diversity gates."""

from __future__ import annotations

import re

from spectrial.models import FeatureCandidate, RepoIntel

_BUGFIX_KEYWORDS = (
    "fix bug",
    "bugfix",
    "regression",
    "crash when",
    "broken",
    "typo",
    "patch existing",
)


def validate_candidate(
    candidate: FeatureCandidate,
    intel: RepoIntel,
    accepted: list[FeatureCandidate],
) -> tuple[bool, list[str]]:
    """Reject bug fixes, already-existing symbols, and duplicate/overlapping tasks."""
    reasons: list[str] = []

    text_lower = f"{candidate.title} {candidate.behavioral_summary}".lower()
    if candidate.is_bug_fix or any(kw in text_lower for kw in _BUGFIX_KEYWORDS):
        reasons.append("Candidate appears to be a bug fix (out of scope).")

    existing = set(intel.all_public_symbols)
    for sym in candidate.new_public_symbols:
        if sym in existing:
            reasons.append(f"Proposed symbol '{sym}' already exists in baseline.")

    if not candidate.acceptance_criteria or len(candidate.acceptance_criteria) < 3:
        reasons.append("Candidate must have at least 3 concrete acceptance criteria.")

    # Diversity check against already-accepted tasks
    cand_tokens = set(re.findall(r"[a-z]{4,}", text_lower))
    for prev in accepted:
        if prev.slug == candidate.slug:
            reasons.append(f"Duplicate slug '{candidate.slug}'.")
        if prev.category.lower() == candidate.category.lower():
            reasons.append(
                f"Category '{candidate.category}' already covered by '{prev.slug}'."
            )
        prev_tokens = set(
            re.findall(r"[a-z]{4,}", f"{prev.title} {prev.behavioral_summary}".lower())
        )
        if cand_tokens and prev_tokens:
            jaccard = len(cand_tokens & prev_tokens) / len(cand_tokens | prev_tokens)
            if jaccard > 0.45:
                reasons.append(
                    f"High semantic overlap (Jaccard={jaccard:.2f}) with '{prev.slug}'."
                )

    return len(reasons) == 0, reasons
