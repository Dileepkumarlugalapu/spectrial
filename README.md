# SpecTrial

**SpecTrial** is a test-first, leakage-resistant, proof-carrying Coding Task Factory for **Harbor v0.25.x**, targeting `pallets/click` (`8.5.1`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).

## Fresh-Clone Setup
**Prerequisites:** Python `>=3.11`, `uv` (or `pip`), `git`, and a running **Docker** daemon with `docker compose`.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
pytest -q
```

## 1. No-LLM Verification of the 5 Shipped Tasks (For Judges)
Reproduce Harbor `nop` (`0.0`), `oracle ×2` (`1.0`), leakage checks, and diff-scoped AST mutation testing across all 5 packages in `tasks_portfolio/` **without any LLM API key**:

```bash
spectrial verify-portfolio --tasks-dir ./tasks_portfolio --evidence-dir ./evidence
```

## 2. Generate Fresh Tasks From Scratch (Requires LLM API Key)
```bash
cp .env.example .env   # add GEMINI_API_KEY, ANTHROPIC_API_KEY, or OPENAI_API_KEY
spectrial ping-llm
spectrial intel --workspace ./work --out ./work/repo_intel.json
spectrial generate --workspace ./work --output-dir ./tasks_new --count 5
```

## Repository Layout
- `spectrial/` — Core factory, leakage/diversity gates, Harbor packager, diff-scoped AST mutation engine, and CLI.
- `tasks_portfolio/` — Consolidated 5 verified Harbor `0.25.0` task packages + reconciled `summary_certificates.json`.
- `evidence/` — Reproducible Harbor `nop` and `oracle ×2` run logs/results for all 5 tasks.
- `certificates/` & `reports/` — Preserved v1 historical certification snapshot (`*.v1.json`).
- `rejected_archive/` — Archived rejected Harbor packages (`interactive-multi-select-prompt`, `context-scoped-resource-cleanup`) demonstrating automated quality filtering.
- `TECH_REPORT.md`, `DEMO_SCRIPT.md`, `SOLUTION_DECK.md` — Technical documentation and walkthrough materials.
