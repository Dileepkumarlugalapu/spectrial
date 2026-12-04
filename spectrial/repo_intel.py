"""Stage 1: Deterministic repository intake and AST intelligence."""

from __future__ import annotations

import ast
import subprocess
from pathlib import Path

from spectrial.models import ModuleSummary, RepoIntel

CLICK_REPO_URL = "https://github.com/pallets/click.git"
CLICK_TAG = "8.5.1"
CLICK_PINNED_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"


def ensure_clean_checkout(
    workspace_dir: Path,
    repo_url: str = CLICK_REPO_URL,
    tag: str = CLICK_TAG,
    expected_commit: str = CLICK_PINNED_COMMIT,
) -> Path:
    """Clone or reset repository to the exact pinned 40-char commit inside an owned scratch dir."""
    if workspace_dir.is_symlink():
        raise RuntimeError(f"Refusing symlinked workspace_dir: {workspace_dir}")
    ws_resolved = workspace_dir.resolve()
    if (ws_resolved / "pyproject.toml").exists() and (ws_resolved / "spectrial").exists():
        raise RuntimeError(
            f"Refusing to run destructive git clean inside SpecTrial source directory: {workspace_dir}"
        )
    repo_dir = ws_resolved / "click"
    if repo_dir.is_symlink():
        raise RuntimeError(f"Refusing symlinked repo_dir: {repo_dir}")
    cwd_resolved = Path.cwd().resolve()
    if cwd_resolved == repo_dir or cwd_resolved.is_relative_to(repo_dir):
        raise RuntimeError(
            f"Refusing to run destructive git clean when cwd is inside repo_dir: {repo_dir}"
        )

    marker = repo_dir / ".git" / ".spectrial_scratch"
    if not repo_dir.exists():
        ws_resolved.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["git", "clone", "--depth", "50", "--branch", tag, repo_url, str(repo_dir)],
            check=True,
        )
        marker.write_text("owned-by-spectrial\n", encoding="utf-8")
    elif not marker.exists():
        raise RuntimeError(
            f"Refusing to run destructive git checkout/clean on unowned repository: {repo_dir}"
        )

    subprocess.run(["git", "-C", str(repo_dir), "checkout", "--force", expected_commit], check=True)
    subprocess.run(["git", "-C", str(repo_dir), "clean", "-fd"], check=True)

    actual = subprocess.check_output(
        ["git", "-C", str(repo_dir), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual != expected_commit:
        raise RuntimeError(f"Commit mismatch: expected {expected_commit}, got {actual}")

    status = subprocess.check_output(
        ["git", "-C", str(repo_dir), "status", "--porcelain"], text=True
    ).strip()
    if status:
        raise RuntimeError(f"Working tree is not clean:\n{status}")

    return repo_dir


def extract_repo_intel(
    repo_dir: Path,
    repo_url: str = CLICK_REPO_URL,
    tag: str = CLICK_TAG,
    base_commit: str = CLICK_PINNED_COMMIT,
) -> RepoIntel:
    """Deterministically parse Click's src/click/*.py AST and tests/ layout."""
    src_dir = repo_dir / "src" / "click"
    tests_dir = repo_dir / "tests"

    modules: list[ModuleSummary] = []
    all_symbols: set[str] = set()

    for py_file in sorted(src_dir.glob("*.py")):
        source = py_file.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(py_file))
        classes: list[str] = []
        funcs: list[str] = []
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                classes.append(node.name)
                all_symbols.add(node.name)
                for item in node.body:
                    if isinstance(item, ast.FunctionDef) and not item.name.startswith("_"):
                        all_symbols.add(f"{node.name}.{item.name}")
            elif isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
                funcs.append(node.name)
                all_symbols.add(node.name)

        modules.append(
            ModuleSummary(
                path=str(py_file.relative_to(repo_dir)),
                classes=classes,
                public_functions=funcs,
                line_count=len(source.splitlines()),
            )
        )

    test_files = sorted(
        str(p.relative_to(repo_dir))
        for p in tests_dir.rglob("test_*.py")
        if p.is_file()
    )

    return RepoIntel(
        repo_url=repo_url,
        tag=tag,
        base_commit=base_commit,
        modules=modules,
        test_files=test_files,
        all_public_symbols=sorted(all_symbols),
    )
