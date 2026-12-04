"""Diff-scoped AST mutation testing for Click feature patches."""

from __future__ import annotations

import ast
import copy
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from spectrial.models import MutationItem, MutationReport

_HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def parse_changed_lines(patch_text: str) -> dict[str, set[int]]:
    """Extract added/modified line numbers per file from a unified diff."""
    changed: dict[str, set[int]] = {}
    current_file: str | None = None
    cur_line = 0

    for raw in patch_text.splitlines():
        if raw.startswith("+++ b/"):
            current_file = raw[6:].strip()
            changed.setdefault(current_file, set())
        elif raw.startswith("@@ ") and current_file:
            m = _HUNK_RE.match(raw)
            if m:
                cur_line = int(m.group(1))
        elif current_file and raw.startswith("+") and not raw.startswith("+++"):
            changed[current_file].add(cur_line)
            cur_line += 1
        elif current_file and not raw.startswith("-"):
            cur_line += 1

    return {k: v for k, v in changed.items() if k.startswith("src/click/") and v}


def _generate_ast_mutants(source: str, target_lines: set[int]) -> list[tuple[int, str, str, str]]:
    """Return list of (lineno, kind, description, mutated_source) scoped to target_lines."""
    tree = ast.parse(source)
    mutants: list[tuple[int, str, str, str]] = []

    for node in ast.walk(tree):
        lineno = getattr(node, "lineno", None)
        if lineno not in target_lines:
            continue

        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            op = node.ops[0]
            swap_map = {
                ast.Eq: ast.NotEq(),
                ast.NotEq: ast.Eq(),
                ast.Lt: ast.GtE(),
                ast.LtE: ast.Gt(),
                ast.Gt: ast.LtE(),
                ast.GtE: ast.Lt(),
                ast.In: ast.NotIn(),
                ast.NotIn: ast.In(),
            }
            for cls, replacement in swap_map.items():
                if isinstance(op, cls):
                    new_tree = copy.deepcopy(tree)
                    for cand in ast.walk(new_tree):
                        if (
                            isinstance(cand, ast.Compare)
                            and getattr(cand, "lineno", None) == lineno
                            and getattr(cand, "col_offset", None) == node.col_offset
                            and len(cand.ops) == 1
                        ):
                            cand.ops[0] = replacement
                            break
                    mutants.append(
                        (
                            lineno,
                            "CompareOp",
                            f"Flipped {cls.__name__} -> {type(replacement).__name__}",
                            ast.unparse(new_tree),
                        )
                    )
                    break

        elif isinstance(node, ast.Constant) and isinstance(node.value, bool):
            new_tree = copy.deepcopy(tree)
            for cand in ast.walk(new_tree):
                if (
                    isinstance(cand, ast.Constant)
                    and getattr(cand, "lineno", None) == lineno
                    and getattr(cand, "col_offset", None) == node.col_offset
                    and isinstance(cand.value, bool)
                ):
                    cand.value = not cand.value
                    break
            mutants.append(
                (
                    lineno,
                    "BoolConst",
                    f"Flipped {node.value} -> {not node.value}",
                    ast.unparse(new_tree),
                )
            )

    return mutants


def run_diff_scoped_mutations(
    repo_dir: Path,
    solution_patch: str,
    feature_test_path: Path,
    max_mutants: int = 8,
) -> MutationReport:
    """Apply solution_patch in an isolated temp copy, inject diff-scoped mutants, and run feature tests."""
    changed = parse_changed_lines(solution_patch)
    items: list[MutationItem] = []

    with tempfile.TemporaryDirectory() as tmp:
        work_repo = Path(tmp) / "click"
        shutil.copytree(repo_dir, work_repo, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        subprocess.run(["git", "-C", str(work_repo), "init", "-q"], check=False)

        patch_file = Path(tmp) / "sol.patch"
        patch_file.write_text(solution_patch, encoding="utf-8")
        subprocess.run(
            ["git", "apply", str(patch_file)],
            cwd=str(work_repo),
            check=True,
        )

        target_test = work_repo / "tests" / feature_test_path.name
        shutil.copy2(feature_test_path, target_test)

        for rel_file, lines in changed.items():
            file_path = work_repo / rel_file
            if not file_path.exists():
                continue
            orig_src = file_path.read_text(encoding="utf-8")
            mutants = _generate_ast_mutants(orig_src, lines)
            for lineno, kind, desc, mutated_src in mutants:
                if len(items) >= max_mutants:
                    break
                file_path.write_text(mutated_src, encoding="utf-8")
                try:
                    proc = subprocess.run(
                        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(target_test)],
                        cwd=str(work_repo),
                        env={
                            **dict(__import__("os").environ),
                            "PYTHONPATH": str(work_repo / "src"),
                            "PYTHONDONTWRITEBYTECODE": "1",
                        },
                        capture_output=True,
                        text=True,
                        timeout=30,
                    )
                    killed = proc.returncode != 0
                    items.append(
                        MutationItem(
                            file=rel_file,
                            line=lineno,
                            kind=kind,
                            description=desc,
                            killed=killed,
                        )
                    )
                except Exception as exc:
                    items.append(
                        MutationItem(
                            file=rel_file,
                            line=lineno,
                            kind=kind,
                            description=desc,
                            killed=True,
                            error=str(exc),
                        )
                    )
                finally:
                    file_path.write_text(orig_src, encoding="utf-8")

    killed_count = sum(1 for i in items if i.killed)
    total = len(items)
    return MutationReport(
        total_mutants=total,
        killed_mutants=killed_count,
        surviving_mutants=total - killed_count,
        kill_rate=round(killed_count / total, 4) if total else 0.0,
        items=items,
    )
