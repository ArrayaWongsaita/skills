"""What changed in a project, committed or not, without touching its staging area."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

SECRET_FILES = (".env*", "*.pem", "*.key")
LOCK_FILES = ("pnpm-lock.yaml", "package-lock.json", "yarn.lock", "uv.lock", "Cargo.lock", "poetry.lock")
_SECRETS = [f":(glob,icase)**/{name}" for name in SECRET_FILES]
_NO_SECRETS = [".", *(f":(exclude,glob,icase)**/{name}" for name in SECRET_FILES)]


class SnapshotError(Exception):
    """git could not do its part."""


def _git(top: Path, *args: str, index: str | None = None, check: bool = True) -> str:
    env = {**os.environ, "GIT_INDEX_FILE": index} if index else None
    run = subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=top, env=env, capture_output=True,
                         stdin=subprocess.DEVNULL)
    if check and run.returncode != 0:
        raise SnapshotError(f"git {args[0]}: {run.stderr.decode(errors='replace').strip()}")
    return run.stdout.decode("utf-8", errors="replace")


def top_folder(folder: Path) -> Path | None:
    try:
        top = _git(folder, "rev-parse", "--show-toplevel").rstrip("\n")
    except (SnapshotError, OSError):
        return None
    return Path(top) if top else None


def start_tree(top: Path) -> str:
    """The tree of the current commit, or an empty one in a repository without a commit."""
    found = _git(top, "rev-parse", "--verify", "-q", "HEAD^{tree}", check=False).strip()
    return found or _git(top, "hash-object", "-w", "-t", "tree", "--stdin").strip()


def take(top: Path) -> str:
    """Save the files as they are now, without secret files, and return the tree's id."""
    real = top / _git(top, "rev-parse", "--git-path", "index").rstrip("\n")
    with tempfile.TemporaryDirectory() as folder:
        index = str(Path(folder) / "index")
        if real.exists():
            shutil.copy2(real, index)  # with its time: git compares it with the files
        _git(top, "rm", "-r", "-f", "-q", "--cached", "--ignore-unmatch", "--", *_SECRETS, index=index)
        # One unreadable file must not stop the review: git leaves it out and saves the others.
        _git(top, "add", "-A", "--ignore-errors", "--", *_NO_SECRETS, index=index, check=False)
        return _git(top, "write-tree", index=index).strip()


def _diff(top: Path, old: str, new: str, *how: str) -> str:
    return _git(top, "diff", "--no-ext-diff", "--no-textconv", "--no-color", "--no-renames", *how, old, new,
                "--", *_NO_SECRETS)


def changed(top: Path, old: str, new: str) -> list[str]:
    return [name for name in _diff(top, old, new, "--name-only", "-z").split("\0") if name]


def line_count(top: Path, old: str, new: str) -> int:
    total = 0
    for row in _diff(top, old, new, "--numstat", "-z").split("\0"):
        if row:
            added, removed, _name = row.split("\t", 2)
            total += 1 if added == "-" else max(1, int(added) + int(removed))
    return total


def diff(top: Path, old: str, new: str, limit: int) -> str:
    names = changed(top, old, new)
    # Lines of a file's content start with a space, + or -, so this can only be a file's header.
    chunks = ("\n" + _diff(top, old, new)).split("\ndiff --git ")[1:]
    shown, named, room = [], [], limit
    for name, chunk in zip(names, chunks, strict=True):
        text = f"diff --git {chunk}"
        if Path(name).name in LOCK_FILES or len(text) > room:
            named.append(name)
        else:
            shown.append(text)
            room -= len(text) + 1
    if named:
        shown.append("Not shown: " + ", ".join(named))
    return "\n".join(shown)
