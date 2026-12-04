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
| Task | Surface | Mutation Result |
|---|---|---|
| `subcommand-aliases` | Command dispatch | `4/4` (`100%`) |
| `comprehensive-cli-testing-assertions` | Test utilities | `5/5` (`100%`) |
| `custom-regex-param-type` | Type system | `1/1` (`100%`) |
| `help-formatter-grid-table-layout` | Help formatting | `4/8` (`50%`) |
| `context-metadata-namespaced-store` | Context state | `1/1` (`100%`) |

## Slide 5: Failure Is Evidence
A candidate achieved `oracle = 1.0` but **`nop = 0.6`** (3/5 tests passed on untouched baseline). SpecTrial **rejected** it, preserved the failure in `rejected_archive/`, and logged batch failures in `reports/batch_failures.v1.json`.

## Slide 6: Reproduce the Result
`make test` → `10/10` (exit `0`)  
`make reproduce` → `5/5 VERIFIED` (exit `0`, **no LLM key required**)  
Dockerized Harbor `0.25.0` · Pinned Click `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)
