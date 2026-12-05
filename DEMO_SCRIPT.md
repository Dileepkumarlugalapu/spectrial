# SpecTrial — 3m 35s Walkthrough Demo Script

**Rule:** ~70% terminal/evidence, ~30% slides. Show real files, real commands, and exit code `0`.

| Time | Visual | Narration Goal |
|---|---|---|
| **0:00–0:15** | Slide 1 (Title) | *"Track 1 doesn't need five hand-written exercises. It needs a factory that generates tasks, rejects weak ones, and produces evidence a judge can reproduce."* |
| **0:15–0:40** | Slide 2 (7-Stage Pipeline) | Walk left-to-right: `AST intel → novelty gate → baseline-failing tests → leakage check → synthesis → Harbor validation → blind convergence → mutation testing`. Point out red rejection exits. |
| **0:40–1:15** | Terminal: `work/repo_intel.json` + `tasks_portfolio/subcommand-aliases/instruction.md` + `validation_certificate.json` | Show concrete lineage for `subcommand-aliases` from AST command-resolution surface → black-box spec → baseline-failing tests → certificate. |
| **1:15–1:45** | Terminal: `evidence/subcommand-aliases/` | Show `nop = 0.0`, `oracle_1 = 1.0`, `oracle_2 = 1.0`, and full Click regression summary (`2,434 passed, 24 skipped, 31,000 upstream stress deselected, 1 xfailed`). |
| **1:45–2:10** | Terminal: `blind_convergence_reward = 1.0` | Explain blind isolation (alternative implementer never sees `tests/` or `solution.patch`). State honestly: *"Strong evidence of solvability, not mathematical proof of uniqueness."* |
| **2:10–2:35** | Slide 4 / Terminal: Per-task mutation counts & patch sizes | Show `4/4` (188L), `5/5` (65L), `1/1` (83L), **`4/8`** (155L), `1/1` (58L). *"On `help-formatter`, 4 mutants survive: 3 real test gaps (`header=False`, scalar/sequence `col_max`) and 1 equivalent dead-code mutant—we classify and report them rather than hiding behind an average."* |
| **2:35–3:05** | Terminal: `rejected_archive/interactive-multi-select-prompt/validation_certificate.json` & `reports/batch_failures.v1.json` | Show the `nop = 0.6` **REJECTED** task. *"A real factory must reject its own bad output."* |
| **3:05–3:25** | Terminal: `make test`, `make reproduce` & `benchmarks/agent_summary.json` | Show `make test` (`10/10`, exit `0`), `make reproduce` (`5/5 VERIFIED`, exit `0`, **no LLM key**), and `terminus-2` (`5/5` solved). |
| **3:25–3:35** | Slide 6 (Close & Limitations) | *"Single-file Click features today, solvable first-try by strong models; next is multi-file difficulty scaling and an issue/docs-aware novelty gate. SpecTrial produces auditable evidence—including evidence against itself."* |
