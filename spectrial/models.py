"""Core Pydantic schemas for SpecTrial task specs, gates, and certificates."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


class ModuleSummary(BaseModel):
    path: str
    classes: list[str] = Field(default_factory=list)
    public_functions: list[str] = Field(default_factory=list)
    line_count: int = 0


class RepoIntel(BaseModel):
    repo_url: str
    tag: str
    base_commit: str
    modules: list[ModuleSummary] = Field(default_factory=list)
    test_files: list[str] = Field(default_factory=list)
    all_public_symbols: list[str] = Field(default_factory=list)


class FeatureCandidate(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9][a-z0-9\-_]{1,64}$")
    title: str
    category: str
    target_modules: list[str]
    behavioral_summary: str
    acceptance_criteria: list[str]
    non_goals: list[str] = Field(default_factory=list)
    new_public_symbols: list[str] = Field(default_factory=list)
    is_bug_fix: bool = False


class LeakageReport(BaseModel):
    passed: bool
    violations: list[str] = Field(default_factory=list)


class MutationItem(BaseModel):
    file: str
    line: int
    kind: str
    description: str
    killed: bool
    error: str | None = None


class MutationReport(BaseModel):
    total_mutants: int = 0
    killed_mutants: int = 0
    surviving_mutants: int = 0
    kill_rate: float = 0.0
    items: list[MutationItem] = Field(default_factory=list)


class HarborTrialSummary(BaseModel):
    agent: str
    reward: float | None
    exceptions: int
    runtime_sec: float | None = None
    result_path: str


class ValidationCertificate(BaseModel):
    schema_version: str = "1.0"
    task_id: str
    repo: str
    base_commit: str
    harbor_version: str
    status: Literal["VERIFIED", "REJECTED"]
    rejection_reasons: list[str] = Field(default_factory=list)
    nop_check: HarborTrialSummary | None = None
    oracle_runs: list[HarborTrialSummary] = Field(default_factory=list)
    blind_convergence_reward: float | None = None
    blind_convergence_note: str = (
        "Blind Convergence Evidence, not mathematical proof of unambiguity."
    )
    leakage_report: LeakageReport
    mutation_report: MutationReport | None = None
    fail_to_pass_count: int = 0
    pass_to_pass_count: int = 0
