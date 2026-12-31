import os
import stat
import sys
import textwrap
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / "evals" / "trial"))

# What every stand-in for `claude` or `cmd` starts with. `said` is the message, `event` prints one JSON line.
PRELUDE = """
import json, os, sys, time
from pathlib import Path
def event(**fields):
    print(json.dumps(fields, ensure_ascii=False), flush=True)
argv, said = sys.argv[1:], sys.stdin.read()
"""


@pytest.fixture(autouse=True)
def no_real_model(tmp_path_factory, monkeypatch):
    """`claude` and `cmd` fail in every test that names no stand-in. A check that is broken would otherwise let a test play a
    whole talk with the real ones, which uses up the owner's plan: that has happened."""
    folder = tmp_path_factory.mktemp("no-real-model")
    for name in ("claude", "cmd"):
        program = folder / name
        program.write_text("#!/bin/sh\necho 'no test may reach a real model' >&2\nexit 1\n", encoding="utf-8")
        program.chmod(0o755)
    monkeypatch.setenv("PATH", os.pathsep.join([str(folder), os.environ["PATH"]]))


@pytest.fixture
def stand_in(tmp_path):
    """Write a program that takes the place of a model's command line. The test gives its body, in one part or more."""

    def make(name: str, *bodies: str) -> str:
        path = tmp_path / name
        path.write_text("\n".join([f"#!{sys.executable}", PRELUDE, *map(textwrap.dedent, bodies)]), encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IXUSR)
        return str(path)

    return make
