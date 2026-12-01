# SpecTrial — Solution Deck (6 Slides)

## Slide 1: Title
**SpecTrial** — *Test-First, Leakage-Resistant, Proof-Carrying Coding Task Factory*  
Innodata AI Hackathon · Track 1 (`pallets/click` @ `cf19179e...` · Harbor `0.25.0`)

## Slide 2: The Problem
- Passing `nop = 0.0` and `oracle = 1.0` proves solvability, **not** benchmark quality.
- AI-generated tasks suffer from partial baseline passes, solution leakage, overfitted tests, and silent regression gaps.

## Slide 3: SpecTrial Architecture
- **Deterministic Intake (`spectrial intel`):** Pinned `8.5.1` AST map (`17` modules, `43` test files).
- **Test-First + No-Leakage:** Observable `instruction.md` → every feature test fails (`rc=1`) on baseline → bounded reference synthesis.
- **Harbor `0.25.0` + Full Regressions:** `nop=0.0`, `oracle=1.0 ×2`, `2,434` upstream tests.
- **Falsification Layer:** Blind `alt_solution.patch` convergence + diff-scoped AST mutants → `validation_certificate.json`.

## Slide 4: Portfolio & Yield Improvement
- **Batch 3 (`0/8`):** Failure classification proved `0` provider errors and exposed missing `__init__.py` export context + partial `nop` passes.
- **Batch 4 (`3/6` = `50%`):** Controlled `__init__.py` context + per-test baseline failure gate completed **5 distinct verified tasks** across `core.py`, `testing.py`, `types.py`, `formatting.py`.

## Slide 5: Honest Evidence & Mutation Audit
- All 5 tasks: `NOP=0.0`, `Oracle=1.0 (×2)`, `Blind Convergence=1.0`, `0` Harbor exceptions.
- `help-formatter-grid-table-layout`: exposed `2/8` (`25%`) mutant kills in v1 → strengthened to `3/8` (`37.5%`) in the reconciled run while preserving v1 certificate and documenting remaining survivors.

## Slide 6: Deliverables & Reproducibility
- Runnable CLI (`spectrial`), 5 Harbor `0.25.0` packages, `certificates/`, `rejected_archive/`, `TECH_REPORT.md`, and live demo.
