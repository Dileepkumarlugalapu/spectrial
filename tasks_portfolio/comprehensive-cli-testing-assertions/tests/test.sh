#!/bin/bash
set -u
cd /app
mkdir -p /logs/verifier

cp /tests/test_feature_comprehensive_cli_testing_assertions.py /app/tests/test_feature_comprehensive_cli_testing_assertions.py

python3 - <<'PY'
import json
import subprocess
from pathlib import Path

f2p = json.loads(Path("/tests/fail_to_pass.json").read_text())
p2p = json.loads(Path("/tests/pass_to_pass.json").read_text())

# 1. Regression check: any failure -> 0.0 (ignore the new feature test file)
p2p_proc = subprocess.run(
    ["pytest", "-q", "--ignore=/app/tests/test_feature_comprehensive_cli_testing_assertions.py", *p2p],
    capture_output=True,
    text=True,
)
print(p2p_proc.stdout)
print(p2p_proc.stderr)
if p2p_proc.returncode != 0:
    Path("/logs/verifier/reward.txt").write_text("0.0\n")
    raise SystemExit(0)

# 2. Feature tests: compute exact passing fraction
passed = 0
for nodeid in f2p:
    res = subprocess.run(["pytest", "-q", nodeid], capture_output=True, text=True)
    print(res.stdout)
    if res.returncode == 0:
        passed += 1
    else:
        print(res.stderr)

reward = (passed / len(f2p)) if f2p else 0.0
Path("/logs/verifier/reward.txt").write_text(f"{reward:.6f}\n")
PY
