"""What changed in a project, committed or not, without touching its staging area."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

SECRET_FILES = (".env*", "*.pem", "*.key")
LOCK_FILES = ("pnpm-lock.yaml", "package-lock.json", "yarn.lock", "uv.lock", "Cargo.lock", "poetry.lock")
_SECRETS = [f":(glob,icase)**/{name}" for name in SECRET_FILES]
_NO_SECRETS = [".", *(f":(exclude,glob,icase)**/{name}" for name in SECRET_FILES)]


class SnapshotError(Exception):
    """git could not do its part."""


def _git(top: Path, *args: str, index: str | None = None, check: bool = True) -> str:
    env = {**os.environ, "GIT_INDEX_FILE": index} if index else None
    # safecrlf only guards what a user commits; here it would hide the work.
    options = ["-c", "core.quotePath=false", "-c", "core.safecrlf=false"]
    try:
        run = subprocess.run(["git", *options, *args], cwd=top, env=env, capture_output=True, stdin=subprocess.DEVNULL)
    except OSError as error:
        raise SnapshotError(f"git did not run in {top}: {error}") from error
    if check and run.returncode != 0:
        raise SnapshotError(f"git {args[0]}: {run.stderr.decode(errors='replace').strip()}")
    return run.stdout.decode("utf-8", errors="replace")


def top_folder(folder: Path) -> Path | None:
    try:
        top = _git(folder, "rev-parse", "--show-toplevel").rstrip("\n")
    except SnapshotError:
        return None
    return Path(top) if top else None


def start_tree(top: Path) -> str:
    """The tree of the current commit, or an empty one in a repository without a commit."""
    found = _git(top, "rev-parse", "--verify", "-q", "HEAD^{tree}", check=False).strip()
    return found or _git(top, "hash-object", "-w", "-t", "tree", "--stdin").strip()


def exists(top: Path, tree: str) -> bool:
    return bool(_git(top, "rev-parse", "--verify", "-q", f"{tree}^{{tree}}", check=False).strip())


def _names(text: str) -> list[str]:
    return [name for name in text.split("\0") if name]


def _embedded(top: Path, index: str | None = None) -> list[str]:
    """Repositories inside this one that it does not track: git lists them as `name/`."""
    others = _names(_git(top, "ls-files", "--others", "--exclude-standard", "-z", index=index))
    return [name.rstrip("/") for name in others if name.endswith("/")]


def nested(top: Path) -> list[str]:
    """Repositories inside this one whose work the diff cannot show. A clean submodule is not one of them."""
    found = _embedded(top)
    modules = _git(top, "config", "--file", ".gitmodules", "--get-regexp", r"\.path$", check=False)
    declared = {line.split(" ", 1)[1] for line in modules.splitlines() if " " in line}
    for row in _names(_git(top, "ls-files", "--stage", "-z")):
        if row.startswith("160000 "):
            name = row.split("\t", 1)[1]
            if not (top / name / ".git").exists():
                continue
            if name not in declared or _git(top / name, "status", "--porcelain", check=False).strip():
                found.append(name)
    return sorted(set(found))


def take(top: Path, unread: list[str] | None = None) -> str:
    """Save the files as they are now, without secret files, and return the tree's id.

    Files that may not be read are left out and added to `unread`. Any other file git cannot save is an error:
    a review of a diff that hides work is worse than no review.
    """
    real = top / _git(top, "rev-parse", "--git-path", "index").rstrip("\n")
    with tempfile.TemporaryDirectory() as folder:
        index = str(Path(folder) / "index")
        if real.exists():
            shutil.copy2(real, index)  # with its time: git compares it with the files
        _git(top, "rm", "-r", "-f", "-q", "--cached", "--ignore-unmatch", "--", *_SECRETS, index=index)
        where = ["--", *_NO_SECRETS, *(f":(exclude,literal){name}" for name in _embedded(top, index))]
        try:
            _git(top, "add", "-A", "--ignore-errors", *where, index=index)
        except SnapshotError as error:
            left = _names(_git(top, "ls-files", "--others", "--modified", "--exclude-standard", "-z", *where, index=index))
            closed = [name for name in left if not os.access(top / name, os.R_OK)]
            missing = sorted(set(left) - set(closed))
            if missing or not closed:
                raise SnapshotError(f"git could not save {name_list(missing)}: {error}") from error
            if unread is not None:
                unread.extend(sorted(set(closed)))
        return _git(top, "write-tree", index=index).strip()


def _diff(top: Path, old: str, new: str, *how: str) -> str:
    return _git(top, "diff", "--no-ext-diff", "--no-textconv", "--no-color", "--no-renames", "--submodule=short", *how, old, new,
                "--", *_NO_SECRETS)


def changed(top: Path, old: str, new: str) -> list[str]:
    return _names(_diff(top, old, new, "--name-only", "-z"))


def line_count(top: Path, old: str, new: str) -> int:
    total = 0
    for row in _diff(top, old, new, "--numstat", "-z").split("\0"):
        if row:
            added, removed, _name = row.split("\t", 2)
            total += 1 if added == "-" else max(1, int(added) + int(removed))
    return total


def name_list(names: Sequence[str], limit: int = 2000) -> str:
    """The names, or as many as fit and how many more there are in which folders."""
    shown, size = [], 0
    for name in names:
        size += len(name) + 2
        if size > limit:
            break
        shown.append(name)
    rest = Counter(name.split("/")[0] for name in names[len(shown):])
    if not rest:
        return ", ".join(shown)
    folders = ", ".join(f"{folder} ({count})" for folder, count in rest.most_common(5))
    return ", ".join([*shown, f"and {rest.total()} more, most in: {folders}"])


def diff(top: Path, old: str, new: str, limit: int) -> str:
    names = changed(top, old, new)
    # Lines of a file's content start with a space, + or -, so this can only be a file's header.
    chunks = ("\n" + _diff(top, old, new)).split("\ndiff --git ")[1:]
    # A file that became a link, or the other way round, has two chunks with one header.
    files: list[str] = []
    for chunk in chunks:
        if files and files[-1].split("\n", 1)[0] == chunk.split("\n", 1)[0]:
            files[-1] += f"\ndiff --git {chunk}"
        else:
            files.append(chunk)
    if len(files) != len(names):
        raise SnapshotError(f"the diff shows {len(files)} files, not {len(names)}")
    shown, named, room = [], [], limit
    for name, chunk in zip(names, files, strict=True):
        text = f"diff --git {chunk}"
        if Path(name).name in LOCK_FILES or len(text) > room:
            named.append(name)
        else:
            shown.append(text)
            room -= len(text) + 1
    if named:
        shown.append("Not shown: " + name_list(named))
    return "\n".join(shown)
