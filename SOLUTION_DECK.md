# SpecTrial — Solution Deck (6 Slides)

## Slide 1: The Claim
**SpecTrial**  
An automated factory for feature-development tasks with rejection evidence, independent convergence, and reproducible Harbor `0.25.0` validation (`pallets/click` @ `cf19179e...`).

## Slide 2: Generate, Challenge, Certify
`AST Intelligence` → `Novelty Gate` → `Baseline-Failing Tests` → `Leakage Check` → `Reference Synthesis` → `Harbor Validation` → `Blind Convergence` → `Diff-Scoped Mutation`  
*(Rejection gates block weak candidates before certification.)*

## Slide 3: The Validation Contract
| Control | Required Result |
|---|---|
| Baseline `nop` | `0.0` |
| `oracle` Run 1 & Run 2 | `1.0`, `1.0` |
| Click Regression Suite | Pass (`2,434` tests) |
| Blind Implementation | `1.0` |
| Certificate | Emitted (`VERIFIED` / `REJECTED`) |

## Slide 4: Five Features Across Five Click Surfaces
| Task | Surface | Patch Lines | Mutation Result |
|---|---|---|---|
| `subcommand-aliases` | Command dispatch | `188` | `4/4` (`100%`) |
| `comprehensive-cli-testing-assertions` | Test utilities | `65` | `5/5` (`100%`) |
| `custom-regex-param-type` | Type system | `83` | `1/1` (`100%`) |
| `help-formatter-grid-table-layout` | Help formatting | `155` | `4/8` (`50%`) |
| `context-metadata-namespaced-store` | Context state | `58` | `1/1` (`100%`) |

**Task 4 Surviving Mutants (`4/8`):** `3` real test gaps (`formatting.py:278` default `header=False`, `:289` scalar `col_max`, `:308` sequence `col_max`) + `1` equivalent dead-code mutant (`:354` unused `line_content_written`).

## Slide 5: Failure Is Evidence
A candidate achieved `oracle = 1.0` but **`nop = 0.6`** (3/5 tests passed on untouched baseline). SpecTrial **rejected** it, preserved the failure in `rejected_archive/`, and logged batch failures in `reports/batch_failures.v1.json`.

## Slide 6: Reproduce & Limitations
`make test` → `10/10` (exit `0`) · `make reproduce` → `5/5 VERIFIED` (exit `0`, **no LLM key required**) · `terminus-2` → `5/5` (`gemini-3.5-flash-lite`)  
Dockerized Harbor `0.25.0` · Pinned Click `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)  
*Known limits & next:* Single-file Click features solvable first-try (`1/1` AST mutants on 2 tasks under current mutator); next is multi-file difficulty scaling and an issue/docs-aware novelty gate.
