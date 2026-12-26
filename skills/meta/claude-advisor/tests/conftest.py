import json
import stat
import sys
import textwrap
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))


@pytest.fixture
def program(tmp_path):
    """Write a stand-in program: a Python script whose body the test supplies."""

    def make(name: str, body: str) -> Path:
        path = tmp_path / name
        path.write_text(f"#!{sys.executable}\nimport json, os, subprocess, sys, time\n" + textwrap.dedent(body), encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IXUSR)
        return path

    return make


@pytest.fixture
def fake_opencode(program, tmp_path):
    """A stand-in `opencode` whose `session export` prints the given export."""

    def make(export: dict) -> Path:
        data = tmp_path / "export.json"
        data.write_text(json.dumps(export), encoding="utf-8")
        return program("fake-opencode", f"""
            assert sys.argv[1:3] == ["session", "export"], sys.argv
            print(open({str(data)!r}, encoding="utf-8").read())
        """)

    return make
