"""Harbor 0.25.x task package builder for Click 8.5.1."""

from __future__ import annotations

import json
import stat
from pathlib import Path

from spectrial.repo_intel import CLICK_PINNED_COMMIT, CLICK_REPO_URL, CLICK_TAG

DOCKERFILE_TEMPLATE = f"""FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends git less && rm -rf /var/lib/apt/lists/*

WORKDIR /app
RUN git clone --depth 50 --branch {CLICK_TAG} {CLICK_REPO_URL} /app \\
    && git checkout {CLICK_PINNED_COMMIT} \\
    && pip install --no-cache-dir -e . pytest hypothesis
"""

SOLVE_SH_TEMPLATE = """#!/bin/bash
set -euo pipefail
cd /app
git apply /solution/solution.patch
"""

TEST_SH_TEMPLATE = """#!/bin/bash
set -u
cd /app
mkdir -p /logs/verifier

cp /tests/{feature_test_name} /app/tests/{feature_test_name}

python3 - <<'PY'
import json
import subprocess
from pathlib import Path

f2p = json.loads(Path("/tests/fail_to_pass.json").read_text())
p2p = json.loads(Path("/tests/pass_to_pass.json").read_text())

# 1. Regression check: any failure -> 0.0 (ignore the new feature test file)
p2p_proc = subprocess.run(
    ["pytest", "-q", "--ignore=/app/tests/{feature_test_name}", *p2p],
    capture_output=True,
    text=True,
)
print(p2p_proc.stdout)
print(p2p_proc.stderr)
if p2p_proc.returncode != 0:
    Path("/logs/verifier/reward.txt").write_text("0.0\\n")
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
Path("/logs/verifier/reward.txt").write_text(f"{{reward:.6f}}\\n")
PY
"""


def build_harbor_package(
    task_dir: Path,
    task_id: str,
    instruction_md: str,
    solution_patch: str,
    feature_test_filename: str,
    feature_test_code: str,
    fail_to_pass_nodeids: list[str],
    pass_to_pass_targets: list[str],
    base_commit: str = CLICK_PINNED_COMMIT,
) -> Path:
    """Write a complete Harbor 0.25.x task directory."""
    (task_dir / "environment").mkdir(parents=True, exist_ok=True)
    (task_dir / "solution").mkdir(parents=True, exist_ok=True)
    (task_dir / "tests").mkdir(parents=True, exist_ok=True)

    task_toml = f"""schema_version = "1.4"

[metadata]
task_id = "{task_id}"
repo = "pallets/click"
base_commit = "{base_commit}"
license = "BSD-3-Clause"

[verifier]
timeout_sec = 600.0

[agent]
timeout_sec = 600.0

[environment]
build_timeout_sec = 600.0
"""
    (task_dir / "task.toml").write_text(task_toml, encoding="utf-8")
    (task_dir / "instruction.md").write_text(instruction_md, encoding="utf-8")
    (task_dir / "environment" / "Dockerfile").write_text(
        DOCKERFILE_TEMPLATE, encoding="utf-8"
    )

    solve_sh = task_dir / "solution" / "solve.sh"
    solve_sh.write_text(SOLVE_SH_TEMPLATE, encoding="utf-8")
    solve_sh.chmod(solve_sh.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    (task_dir / "solution" / "solution.patch").write_text(
        solution_patch, encoding="utf-8"
    )

    (task_dir / "tests" / feature_test_filename).write_text(
        feature_test_code, encoding="utf-8"
    )
    (task_dir / "tests" / "fail_to_pass.json").write_text(
        json.dumps(fail_to_pass_nodeids, indent=2) + "\n", encoding="utf-8"
    )
    (task_dir / "tests" / "pass_to_pass.json").write_text(
        json.dumps(pass_to_pass_targets, indent=2) + "\n", encoding="utf-8"
    )

    test_sh = task_dir / "tests" / "test.sh"
    test_sh.write_text(
        TEST_SH_TEMPLATE.format(feature_test_name=feature_test_filename),
        encoding="utf-8",
    )
    test_sh.chmod(test_sh.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return task_dir
