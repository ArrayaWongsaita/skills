import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parents[1]
GIT = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "Ann", "GIT_AUTHOR_EMAIL": "ann@example.com",
       "GIT_COMMITTER_NAME": "Ann", "GIT_COMMITTER_EMAIL": "ann@example.com"}  # and not the settings of whoever runs the tests
sys.path.insert(0, str(SKILL_DIR / "scripts"))
sys.path.insert(0, str(SKILL_DIR / "template"))


class Project:
    """A made-up project: one source file, and a wiki that holds only its script. It has no git before `commit` is called."""

    def __init__(self, root: Path):
        self.root = root
        self.write("src/pay.ts", "export const fee = 1\n")
        (root / "wiki").mkdir()
        shutil.copy(SKILL_DIR / "template" / "wiki.py", root / "wiki" / "wiki.py")

    def write(self, path: str, text: str) -> Path:
        """Write a file as it is given, line endings included."""
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8"))
        return target

    def page(self, name: str, covers: str | None = "[src/pay.ts]", body: str = "## Rules\n- Never floats.\n",
             summary: str | None = "Payments", checked: str | None = "2026-12-01", about: str | None = None) -> Path:
        fields = {"summary": summary, "covers": covers, "about": about, "checked": checked}
        lines = [f"{key}: {value}" for key, value in fields.items() if value is not None]
        return self.write(f"wiki/{name}.md", "\n".join(["---", *lines, "---", body]))

    def run(self, *args: str, cwd: str = ".", script: str = "wiki/wiki.py", python: str = sys.executable,
            env: dict | None = None) -> subprocess.CompletedProcess:
        """Run the project's own copy of the script, by its path from `cwd`, the way an agent does."""
        folder = self.root / cwd
        return subprocess.run([python, os.path.relpath(self.root / script, folder), *args], cwd=folder, capture_output=True,
                              text=True, encoding="utf-8", env={**os.environ, **GIT, **(env or {})})

    def git(self, *args: str, cwd: Path | None = None) -> str:
        return subprocess.run(["git", *args], cwd=cwd or self.root, check=True, capture_output=True, text=True, encoding="utf-8",
                              env={**os.environ, **GIT}).stdout

    def commit(self, message: str = "Work") -> str:
        """Commit everything, in a new repository when there is none; the short name of the commit."""
        if not (self.root / ".git").exists():
            self.git("init", "-q", "-b", "main")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "--short", "HEAD").strip()


@pytest.fixture
def project(tmp_path) -> Project:
    root = tmp_path / "project"
    root.mkdir()
    return Project(root)


def lines(result: subprocess.CompletedProcess, kind: str = "[a-z]+") -> list[str]:
    """The printed lines that name a problem: those of one kind, or all."""
    return [line for line in result.stdout.splitlines() if re.match(f"{kind}  wiki/", line)]


def heads(result: subprocess.CompletedProcess) -> list[str]:
    """The lines of `for` that start a page."""
    return [line for line in result.stdout.splitlines() if line.startswith("wiki/")]
