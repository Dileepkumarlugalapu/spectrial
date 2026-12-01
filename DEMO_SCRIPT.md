# SpecTrial — Walkthrough Demo Script (3–4 Minutes)

1. **Hook & Baseline Proof (0:00–0:45):**
   - Show `spectrial intel` verifying `pallets/click` @ `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (`17` modules, `43` test files).
   - Explain Harbor `0.25.0` Docker validation (`nop=0.0`, `oracle=1.0 ×2`, full `2,434`-test regression suite).
2. **Test-First + Leakage Prevention (0:45–1:30):**
   - Show `instruction.md` → `test_feature_<slug>.py` failing on baseline before `solution.patch` exists.
   - Show `spectrial`'s anti-leakage gate and `test_alternative_mode_never_sees_feature_tests`.
3. **Rejecting Weak Tasks Live (1:30–2:15):**
   - Show `rejected_archive/interactive-multi-select-prompt/validation_certificate.json` (`oracle = 1.0`, but `nop = 0.6` → **`REJECTED`**) and `reports/batch_failures.v1.json` (`QUALITY_FAILURE` / `SYNTHESIS_FAILURE`).
4. **Certifying a Valid Task + Blind Convergence (2:15–3:00):**
   - Show `tasks_portfolio/subcommand-aliases/validation_certificate.json` (`nop=0.0`, `oracle=1.0, 1.0`, `blind_convergence_reward=1.0`, `4/4` mutants killed → **`VERIFIED`**).
5. **Exposing Surviving Mutants Honestly (3:00–3:45):**
   - Compare `certificates/help-formatter-grid-table-layout.v1.json` (`2/8` = `25%` kills) vs. strengthened reconciled run (`3/8` = `37.5%` kills) — demonstrating that SpecTrial does not hide test weaknesses behind a green `oracle=1.0` badge.
