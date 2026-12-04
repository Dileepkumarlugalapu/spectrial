# SpecTrial — Technical Report & Architecture Documentation

**Track:** Innodata AI Hackathon — Track 1 (Coding Task Factory)  
**Target Repository:** `pallets/click` @ tag `8.5.1` (pinned commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)  
**Evaluation Harness:** Harbor `0.25.0` (`harbor==0.25.*`) + Docker Engine `29.5.2` (Colima)  

---

## 1. Problem Statement & Core Design Thesis
Most automated coding-task generators trust their own outputs once a single LLM-generated patch passes LLM-generated tests. **SpecTrial** inverts that assumption: it treats every generated task as *untrusted* until it survives **test-first baseline rejection**, **Harbor Docker execution (`nop=0.0`, `oracle=1.0 ×2`)**, **anti-leakage static checks**, **blind alternative-implementation convergence**, and **diff-scoped AST mutation testing**—recording all evidence (including rejections and surviving mutants) in `validation_certificate.json`.

---

## 2. Pipeline Architecture
1. **Deterministic Repo Intake & AST Intelligence (`spectrial/repo_intel.py`):**
   - Clones `pallets/click`, resets to `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, verifies `git rev-parse HEAD` and clean tree.
   - AST-parses `src/click/*.py` (`17` modules) and `tests/` (`43` test files) into `work/repo_intel.json`.
2. **Diversity & Novelty Gate (`spectrial/quality_gate.py`):**
   - Rejects bug fixes (`is_bug_fix` / bug-fix keywords), existing baseline symbols, insufficient acceptance criteria (`<3`), duplicate categories, and high semantic overlap (Jaccard `> 0.45`).
3. **Test-First & Leakage-Resistant Authoring (`spectrial/authoring.py`, `spectrial/leakage.py`):**
   - **Contract (`instruction.md`):** Observable behavior only; scanned for private `_` identifiers, test names, diff markers, and line numbers.
   - **Test-First (`tests/test_feature_<slug>.py`):** Authored blind to any solution; verified via `pytest --collect-only` (`>= 5` tests) and verified that **every individual test fails cleanly (`rc == 1`)** on the untouched baseline (preventing `SyntaxError` false negatives and `nop > 0.0` partial passes).
   - **Reference Patch (`solution/solution.patch`):** Synthesized with bounded `max_attempts=4` search/replace repair, with `src/click/__init__.py` provided as controlled export context.
4. **Harbor `0.25.0` Packager & Validator (`spectrial/packager.py`, `spectrial/validator.py`):**
   - Bridges Hackathon Guide and Harbor `0.25.0` specs by shipping both `solution/solution.patch` + `solution/solve.sh` and `tests/fail_to_pass.json` + `tests/pass_to_pass.json` + `tests/test.sh`.
   - `tests/test.sh` runs the full Click regression suite (`tests`, ignoring the new feature file: `2434 passed, 24 skipped, 31000 upstream stress deselected, 1 xfailed` in Docker) and computes exact fractional reward into `/logs/verifier/reward.txt`.
   - Executes `harbor run` for `nop` (`0.0`) and `oracle` (`1.0`, `×2` repeatability).
5. **Falsification & Certification (`spectrial/mutation.py`, `spectrial/cli.py`):**
   - **Blind Convergence:** Synthesizes an independent `alt_solution.patch` blind to both `solution.patch` and `tests/test_feature_*.py`, then runs it through Harbor `oracle` (labeled *Blind Convergence Evidence, not mathematical proof of unambiguity*).
   - **Diff-Scoped AST Mutation:** Mutates `CompareOp` and `BoolConst` nodes strictly on changed lines of `solution.patch` in an isolated worktree.
   - **Honest Certification:** Emits `validation_certificate.json` (`VERIFIED` only if all gates pass; otherwise `REJECTED`).

---

## 3. Declared Models, Tools, and Reused Components
- **Models (`litellm`):** `gemini/gemini-3-flash-preview` (with automatic fallback on `503`/`429` to `gemini/gemini-3.6-flash`, `gemini/gemini-3.5-flash`, `gemini/gemini-3.5-flash-lite`, `gemini/gemini-3.1-flash-lite`). Provider-agnostic via `SPECTRIAL_MODEL` and env keys (`GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`).
- **Frameworks & Libraries:** `harbor==0.25.0`, `pytest`, `hypothesis`, `pydantic`, `typer`, `rich`, `python-dotenv`, `litellm`, Docker + `docker-compose` + `docker-buildx`.
- **Reused Upstream Target:** `pallets/click` (`8.5.1`, BSD-3-Clause), unmodified at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`.

---

## 4. Verified 5-Task Portfolio Summary

| # | Task | Module | `NOP` | `Oracle (×2)` | Blind Conv. | `f2p` | Mutants Killed |
|---|---|---|---|---|---|---|---|
| 1 | `subcommand-aliases` *(Pilot)* | `core.py` | `0.0` | `1.0, 1.0` | `1.0` | `9` | `4/4` (`100%`) |
| 2 | `comprehensive-cli-testing-assertions` | `testing.py` | `0.0` | `1.0, 1.0` | `1.0` | `7` | `5/5` (`100%`) |
| 3 | `custom-regex-param-type` | `types.py` | `0.0` | `1.0, 1.0` | `1.0` | `5` | `1/1` (`100%`) |
| 4 | `help-formatter-grid-table-layout` | `formatting.py` | `0.0` | `1.0, 1.0` | `1.0` | `7` | `4/8` (`50%`, up from `2/8` in v1) |
| 5 | `context-metadata-namespaced-store` | `core.py` | `0.0` | `1.0, 1.0` | `1.0` | `6` | `1/1` (`100%`) |

All 5 packages are consolidated in `tasks_portfolio/` and independently reproducible without any LLM API key via:
```bash
spectrial verify-portfolio --tasks-dir ./tasks_portfolio --evidence-dir ./evidence
```

### Real Coding-Agent Benchmark (`terminus-2` via Harbor)
All 5 verified tasks were also evaluated end-to-end inside Docker using Harbor's built-in `terminus-2` agent (`gemini/gemini-3.5-flash-lite`), proving solvability from `instruction.md` alone across a ~4× token-effort gradient ([benchmarks/agent_summary.json](benchmarks/agent_summary.json)):

| Task | Agent | Reward | Input Tokens | Output Tokens |
|---|---|---:|---:|---:|
| `context-metadata-namespaced-store` | `terminus-2` | `1.0` | `296,119` | `8,139` |
| `comprehensive-cli-testing-assertions` | `terminus-2` | `1.0` | `496,184` | `13,272` |
| `custom-regex-param-type` | `terminus-2` | `1.0` | `825,553` | `16,996` |
| `subcommand-aliases` | `terminus-2` | `1.0` | `1,122,000` | `18,561` |
| `help-formatter-grid-table-layout` | `terminus-2` | `1.0` | `1,151,006` | `24,540` |

---

## 5. Failure Analysis & Rejected Candidates
Documented rejections are preserved in `rejected_archive/` and `reports/batch_failures.v1.json`:
- **Batch 3 (`0/8` yield):** `2` candidates reached Harbor and were `REJECTED` (`interactive-multi-select-prompt` with `nop = 0.6`, `context-scoped-resource-cleanup` with `nop = 0.166667`, preserved in `rejected_archive/`); the other candidates failed earlier during authoring/synthesis before Harbor packaging.
- **Batch 4 (`3/6` = `50%` yield):** After adding controlled `__init__.py` context and per-test baseline failure enforcement, `3` passed all gates and `3` were cleanly rejected (`1 QUALITY_FAILURE`, `1 SYNTHESIS_FAILURE`, `1 MODEL_FAILURE`, logged in `reports/batch_failures.v1.json`).
- **Formatter Mutation Pass:** `help-formatter-grid-table-layout` v1 had `2/8` (`25%`) mutant kills; adding 2 boundary/header tests raised kill rate to `4/8` (`50%`) deterministically (with `PYTHONDONTWRITEBYTECODE=1` and `-p no:cacheprovider`), while transparently retaining the 4 remaining survivors (including 1 equivalent dead-code mutant on line 354) and preserving `certificates/help-formatter-grid-table-layout.v1.json`.
