import os
import stat
import sys
import textwrap
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

# What every stand-in starts with: helpers that print the JSON lines the real `cmd` prints.
PRELUDE = """
import json, os, signal, subprocess, sys, time
argv = sys.argv[1:]
def event(type, **fields):
    print(json.dumps({'type': 'event', 'event': {'type': type, **fields}}), flush=True)
def start(session='abc-123'):
    event('run_start', sessionId=session)
def result(subtype='success', **fields):
    print(json.dumps({'type': 'result', 'subtype': subtype, 'finalText': '', **fields}), flush=True)
"""


@pytest.fixture(autouse=True)
def short_waits(monkeypatch):
    """Poll often and give a stopped worker little time, so the tests do not wait for the real delays."""
    import cmd_turn

    monkeypatch.setattr(cmd_turn, "POLL_SECONDS", 0.02)
    monkeypatch.setattr(cmd_turn, "TERM_SECONDS", 1)


@pytest.fixture
def fake_cmd(tmp_path):
    """Write a stand-in for the `cmd` binary: a Python script whose body the test supplies."""

    def make(body: str) -> Path:
        path = tmp_path / "fake-cmd"
        path.write_text(f"#!{sys.executable}\n" + PRELUDE + textwrap.dedent(body), encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IXUSR)
        return path

    return make


@pytest.fixture
def project(tmp_path):
    folder = tmp_path / "project"
    folder.mkdir()
    return folder


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def wait_until(predicate, seconds: float = 15) -> None:
    """Poll until `predicate()` is true; fail the test if it is not true within `seconds`."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.05)
    pytest.fail(f"condition not met within {seconds} s")
