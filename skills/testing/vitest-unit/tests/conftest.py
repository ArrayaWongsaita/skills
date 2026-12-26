import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parents[1]
MODEL = Path(__file__).resolve().parent / "project"
# Another node_modules with vitest and typescript, to run the tests with another version of Vitest.
MODULES = Path(os.environ.get("VITEST_UNIT_MODULES", MODEL / "node_modules"))
sys.path.insert(0, str(SKILL_DIR / "scripts"))


class Project:
    """A copy of tests/project in git, with one commit and the scripts of the skill."""

    def __init__(self, root: Path):
        self.root = root
        shutil.copytree(MODEL / "src", root / "src")
        shutil.copy(MODEL / "package.json", root)
        (root / "node_modules").symlink_to(MODULES)
        (root / "scripts").mkdir()
        for script in (SKILL_DIR / "template").glob("*.mjs"):
            shutil.copy(script, root / "scripts")
        self.write(".gitignore", "node_modules\n")
        self.git("init", "-q", "-b", "main")
        self.commit()

    def write(self, path: str, text: str) -> Path:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return target

    def add(self, path: str, text: str = "\n// changed\n") -> None:
        with open(self.root / path, "a", encoding="utf-8") as file:
            file.write(text)

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@example.invalid", *args], cwd=self.root,
                              capture_output=True, text=True, check=True).stdout

    def commit(self) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")

    def run(self, script: str, *args: str) -> subprocess.CompletedProcess:
        result = subprocess.run(["node", f"scripts/{script}.mjs", *args], cwd=self.root, capture_output=True, text=True,
                                encoding="utf-8", env={**os.environ, "NO_COLOR": "1", "CI": ""})
        result.stdout = re.sub(r"\x1b\[[0-9;]*m", "", result.stdout + result.stderr)
        return result


@pytest.fixture
def project(tmp_path) -> Project:
    if not (MODULES / "vitest").exists():
        pytest.skip("pnpm --dir skills/testing/vitest-unit/tests/project install --frozen-lockfile")
    return Project(tmp_path)
