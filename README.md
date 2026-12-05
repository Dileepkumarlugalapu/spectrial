# SpecTrial

**SpecTrial produces auditable evidence—including evidence against itself.**  
An automated, test-first, leakage-resistant Coding Task Factory for **Harbor v0.25.x**, targeting `pallets/click` (`8.5.1`, pinned commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).

## Quick Reproduction (No LLM API Key Required)
**Prerequisites:** Python `>=3.11`, `git`, and a running **Docker** daemon with `docker compose`.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
make test        # ~1s   -> 10 passed (unit tests for leakage, diversity, failure classes, checkout safety)
make reproduce   # ~6.5m -> 5/5 VERIFIED (runs Harbor nop + oracle x2 + deterministic diff-scoped AST mutations in Docker; updates evidence/ and certificates/)
```

> **Note:** `make reproduce` revalidates the 5 shipped Harbor task packages deterministically without an LLM key. To regenerate new tasks from scratch using an LLM, use `spectrial generate` (requires `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, or `OPENAI_API_KEY`).

---

## Verified 5-Task Portfolio (Evidence Index)

Every task runs in isolated Docker (`harbor==0.25.0`) against Click's full upstream regression suite (`2,434 passed, 24 skipped, 31,000 upstream stress deselected, 1 xfailed`).

| Task | Click Surface | Spec | `NOP` | `Oracle (×2)` | Blind Conv. | Patch Lines | Mutants | Certificate |
|---|---|---|---|---|---|---|---|---|
| `subcommand-aliases` | Command dispatch | [instruction.md](tasks_portfolio/subcommand-aliases/instruction.md) | `0.0` | `1.0, 1.0` | `1.0` | `188` | `4/4` (`100%`) | [certificate](tasks_portfolio/subcommand-aliases/validation_certificate.json) |
| `comprehensive-cli-testing-assertions` | Test utilities | [instruction.md](tasks_portfolio/comprehensive-cli-testing-assertions/instruction.md) | `0.0` | `1.0, 1.0` | `1.0` | `65` | `5/5` (`100%`) | [certificate](tasks_portfolio/comprehensive-cli-testing-assertions/validation_certificate.json) |
| `custom-regex-param-type` | Type system | [instruction.md](tasks_portfolio/custom-regex-param-type/instruction.md) | `0.0` | `1.0, 1.0` | `1.0` | `83` | `1/1` (`100%`) | [certificate](tasks_portfolio/custom-regex-param-type/validation_certificate.json) |
| `help-formatter-grid-table-layout` | Help formatting | [instruction.md](tasks_portfolio/help-formatter-grid-table-layout/instruction.md) | `0.0` | `1.0, 1.0` | `1.0` | `155` | `4/8` (`50%`) | [certificate](tasks_portfolio/help-formatter-grid-table-layout/validation_certificate.json) |
| `context-metadata-namespaced-store` | Context state | [instruction.md](tasks_portfolio/context-metadata-namespaced-store/instruction.md) | `0.0` | `1.0, 1.0` | `1.0` | `58` | `1/1` (`100%`) | [certificate](tasks_portfolio/context-metadata-namespaced-store/validation_certificate.json) |

### Task 4 Surviving Mutant Classification (`help-formatter-grid-table-layout`, `4/8`)
| `src/click/formatting.py` | Mutant | Classification | Explanation |
|---|---|---|---|
| Line `278` | `BoolConst` (`False -> True` on `header: bool = False`) | **Real test gap** | Existing tests do not assert absence of the `---` divider when `header` is omitted |
| Line `289` | `CompareOp` (`<= -> >` on `isinstance(col_max, int) and col_max <= 0`) | **Real test gap** | Existing tests do not exercise scalar `int` `col_max` validation/usage |
| Line `308` | `CompareOp` (`< -> >=` on `idx < len(col_max)`) | **Real test gap** | Existing tests do not exercise sequence `col_max` (`list`/`tuple`) indexing |
| Line `354` | `BoolConst` (`False -> True` on `line_content_written = False`) | **Equivalent (dead code)** | Unused local variable; never read in `write_grid` |

- **Aggregate Summary:** [tasks_portfolio/summary_certificates.json](tasks_portfolio/summary_certificates.json)
- **Harbor Run Artifacts:** [evidence/](evidence/)
- **Live Coding-Agent Benchmark (`terminus-2`):** [benchmarks/agent_summary.json](benchmarks/agent_summary.json) (`5/5` solved inside Docker with `gemini/gemini-3.5-flash-lite`, spanning `296k`–`1.15M` input tokens across the 5 tasks)
- **Historical v1 Snapshot:** [certificates/](certificates/) (`5` v1 certificates) & [reports/summary_certificates.v1.json](reports/summary_certificates.v1.json) (`4` Batch-2/4 v1 entries; pilot v1 is in `certificates/subcommand-aliases.v1.json`)
- **Rejected Candidates & Failure Logs:** [rejected_archive/](rejected_archive/) (`2` Batch-3 Harbor rejections: `nop=0.6`, `nop=0.166667`) & [reports/batch_failures.v1.json](reports/batch_failures.v1.json) (`3` Batch-4 pre-Harbor rejections)
- **Methodology & Limitations:** [TECH_REPORT.md](TECH_REPORT.md) | **Demo Script:** [DEMO_SCRIPT.md](DEMO_SCRIPT.md) | **Deck:** [SOLUTION_DECK.md](SOLUTION_DECK.md)

---

## Automation and Human Intervention
- **Fully Deterministic Stages:** Repository checkout/pinning (`cf19179e...`), AST symbol extraction (`spectrial intel`), diversity/novelty filtering (`quality_gate.py`), anti-leakage scanning (`leakage.py`), Harbor packaging (`packager.py`), Harbor `nop`/`oracle` execution (`validator.py`), diff-scoped AST mutation testing (`mutation.py`), and certificate emission.
- **LLM-Assisted Stages (`spectrial generate`):** Candidate proposal, `instruction.md` authoring, test-first feature suite generation, reference patch synthesis, and blind alternative implementation synthesis. Requires an API key in `.env`.
- **Human Interventions (Disclosed):**
  1. All 5 tasks were generated by `spectrial generate` across the pilot (`subcommand-aliases`), Batch 2 (`comprehensive-cli-testing-assertions`), and Batch 4 (`custom-regex-param-type`, `help-formatter-grid-table-layout`, `context-metadata-namespaced-store`), while rejected candidates (`0/8` in Batch 3, `3/6` in Batch 4) are preserved in `rejected_archive/` and `reports/batch_failures.v1.json`.
  2. For `help-formatter-grid-table-layout`, 2 boundary/header tests were added in a bounded quality pass after v1 (`2/8` -> `4/8` mutant kills), with the original v1 record preserved in [certificates/help-formatter-grid-table-layout.v1.json](certificates/help-formatter-grid-table-layout.v1.json).
- **Limitations & Next Steps:** `help-formatter-grid-table-layout` still has 4 surviving mutants (`4/8` = `50%`: 3 real test gaps + 1 equivalent dead-code mutant, classified above). Current tasks target single-file Click surfaces and are solvable first-try by strong coding models (`blind_convergence_reward = 1.0`, `terminus-2` `5/5`); `custom-regex-param-type` (83 patch lines) and `context-metadata-namespaced-store` (58 patch lines) each expose only `1` AST mutant under the current operator/constant mutator. Blind convergence (`alt_impl = 1.0`) is supporting evidence of spec solvability, not mathematical proof of unambiguity. Next steps: multi-file difficulty scaling, an issue-tracker/docs-aware novelty gate, and expanding mutators beyond single-line AST operators. Note that `runtime_sec` in certificates is wall-clock time measured around `harbor run` (while Harbor's `result.json` records `started_at`/`finished_at`).

---

## Regenerate Tasks From Scratch (Requires LLM API Key)
```bash
cp .env.example .env   # add GEMINI_API_KEY, ANTHROPIC_API_KEY, or OPENAI_API_KEY
spectrial ping-llm
spectrial intel --workspace ./work --out ./work/repo_intel.json
spectrial generate --workspace ./work --output-dir ./tasks_new --count 5
```
