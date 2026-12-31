import subprocess
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1]
MODULES = SKILL / "tests/project/node_modules"


@pytest.fixture(params=["typescript", "typescript-7"])
def project(tmp_path, request):
    """A project with nothing but TypeScript: 5.9, and 7.1, which gives scripts the same things in other places."""
    if not (MODULES / request.param).exists():
        pytest.skip("pnpm --dir skills/coding/readable-code/tests/project install --frozen-lockfile")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules/typescript").symlink_to(MODULES / request.param)
    (tmp_path / "package.json").write_text('{"name": "sample", "type": "module"}')
    (tmp_path / ".gitignore").write_text("node_modules\n")
    return tmp_path


def git(project, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=project, check=True, capture_output=True)


def run(project, *names):
    return subprocess.run(["node", str(SKILL / "scripts/readable.mjs"), *names], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)


def places(project, code, name="code.ts"):
    (project / name).write_text(code)
    done = run(project, name)
    assert done.returncode == 0, done.stderr
    return [line.strip() for line in done.stdout.splitlines() if line.startswith("  ")]
