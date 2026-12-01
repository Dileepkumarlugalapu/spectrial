.PHONY: test reproduce

test:
	.venv/bin/pytest -q

reproduce:
	.venv/bin/spectrial verify-portfolio --tasks-dir ./tasks_portfolio --evidence-dir ./evidence
