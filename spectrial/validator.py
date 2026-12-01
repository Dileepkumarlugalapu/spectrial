"""Harbor 0.25.x Docker execution and Blind Convergence validator."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from spectrial.models import HarborTrialSummary


def get_harbor_bin() -> str:
    """Locate harbor CLI in current Python environment or PATH."""
    candidate = Path(sys.executable).parent / "harbor"
    if candidate.exists():
        return str(candidate)
    found = shutil.which("harbor")
    if found:
        return found
    raise RuntimeError("harbor CLI not found in current venv or PATH.")


def get_harbor_version() -> str:
    return subprocess.check_output([get_harbor_bin(), "--version"], text=True).strip()


def run_harbor_trial(
    task_dir: Path,
    agent: str,
    out_dir: Path,
    delete_container: bool = False,
) -> HarborTrialSummary:
    """Execute `harbor run` for a given agent (`nop` or `oracle`) and parse result.json."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        get_harbor_bin(),
        "run",
        "-p",
        str(task_dir),
        "-a",
        agent,
        "-k",
        "1",
        "-o",
        str(out_dir),
        "--delete" if delete_container else "--no-delete",
        "-y",
    ]
    t0 = time.monotonic()
    subprocess.run(cmd, check=True)
    elapsed = round(time.monotonic() - t0, 2)

    result_files = sorted(out_dir.glob("*/result.json"))
    if not result_files:
        raise RuntimeError(f"No result.json found under {out_dir}")
    top_result_path = result_files[-1]
    data = json.loads(top_result_path.read_text(encoding="utf-8"))

    eval_key = next(iter(data["stats"]["evals"]))
    eval_stats = data["stats"]["evals"][eval_key]
    n_errors = int(eval_stats.get("n_errors", 0))
    reward_stats = eval_stats.get("reward_stats", {}).get("reward", {})
    reward: float | None = None
    if reward_stats:
        reward = float(next(iter(reward_stats.keys())))
    elif n_errors == 0 and eval_stats.get("metrics"):
        reward = float(eval_stats["metrics"][0].get("mean", 0.0))

    return HarborTrialSummary(
        agent=agent,
        reward=reward,
        exceptions=n_errors,
        runtime_sec=elapsed,
        result_path=str(top_result_path),
    )


def run_blind_convergence_check(
    task_dir: Path,
    alt_solution_patch: str,
    out_dir: Path,
) -> float | None:
    """Validate an independent alternative patch in a temporary copy of task_dir via Harbor oracle."""
    with tempfile.TemporaryDirectory() as tmp:
        alt_task = Path(tmp) / task_dir.name
        shutil.copytree(task_dir, alt_task)
        (alt_task / "solution" / "solution.patch").write_text(
            alt_solution_patch, encoding="utf-8"
        )
        summary = run_harbor_trial(
            alt_task, agent="oracle", out_dir=out_dir, delete_container=True
        )
        return summary.reward
