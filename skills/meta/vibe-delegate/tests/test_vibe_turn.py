import json
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

import vibe_turn
from conftest import alive, wait_until

# A stand-in body: finds --output-dir in its own argv and writes an export.json there, the way vibe does.
EXPORT = """
argv = sys.argv[1:]
out = argv[argv.index('--output-dir') + 1]
os.makedirs(out, exist_ok=True)
def export(**fields):
    open(os.path.join(out, 'export.json'), 'w').write(__import__('json').dumps(fields))
"""


def turn(fake, project, tmp_path, *extra, message="do the thing"):
    log = tmp_path / "turn.log"
    code = vibe_turn.main(["--vibe", str(fake), "--dir", str(project), "--out", str(log), *extra, message])
    return code, log.read_text(encoding="utf-8"), log


def test_a_new_turn_runs_vibe_headless_with_the_default_model_at_max_thinking(fake_vibe, project, tmp_path, capsys):
    fake = fake_vibe(EXPORT + "print('ARGV', argv, flush=True); export(outcome='finished', session_id='abc-123')")
    code, text, log = turn(fake, project, tmp_path)
    assert code == 0
    assert "'--auto-approve'" in text and "'--prompt-file'" in text
    assert "'--model', 'deepseek-v4-1-flash-1017', '--thinking', 'max'" in text
    assert "'--resume'" not in text
    assert vibe_turn.DEFAULT_MODEL == "deepseek-v4-1-flash-1017" and vibe_turn.DEFAULT_THINKING == "max"
    assert f"'--workdir', '{project.resolve()}'" in text
    assert capsys.readouterr().out.strip() == f"status=done exit=0 session=abc-123 log={log}"


def test_model_and_thinking_replace_the_defaults(fake_vibe, project, tmp_path):
    fake = fake_vibe(EXPORT + "print('ARGV', argv, flush=True); export(outcome='finished')")
    _, text, _ = turn(fake, project, tmp_path, "--model", "other-alias", "--thinking", "high", "--max-turns", "7", "--max-price", "0.5")
    assert "'--model', 'other-alias', '--thinking', 'high'" in text
    assert "'--max-turns', '7'" in text and "'--max-price', '0.5'" in text


def test_a_resumed_turn_sends_the_session_and_no_model_or_thinking(fake_vibe, project, tmp_path):
    fake = fake_vibe(EXPORT + "print('ARGV', argv, flush=True); export(outcome='finished', session_id='abc-123')")
    _, text, _ = turn(fake, project, tmp_path, "--resume", "abc-123")
    assert "'--resume', 'abc-123'" in text
    assert "'--model'" not in text and "'--thinking'" not in text


def test_the_message_goes_in_a_prompt_file_so_a_leading_dash_is_safe(fake_vibe, project, tmp_path):
    fake = fake_vibe(EXPORT + "print('PROMPT', open(argv[argv.index('--prompt-file') + 1]).read(), flush=True); export(outcome='finished')")
    code, text, log = turn(fake, project, tmp_path, message="--do the thing\nwith two lines")
    assert code == 0
    assert "PROMPT --do the thing\nwith two lines" in text
    assert (tmp_path / "turn.log.prompt").read_text() == "--do the thing\nwith two lines"


def test_vibe_runs_in_the_project_folder(fake_vibe, project, tmp_path):
    fake = fake_vibe(EXPORT + "print('CWD', os.getcwd(), flush=True); export(outcome='finished')")
    _, text, _ = turn(fake, project, tmp_path)
    assert f"CWD {project.resolve()}" in text


def test_a_deadline_outcome_is_a_timeout_exit_2(fake_vibe, project, tmp_path, capsys):
    fake = fake_vibe(EXPORT + "export(outcome='deadline', stop_reason='interrupted', session_id='s1'); sys.exit(3)")
    code, _, _ = turn(fake, project, tmp_path)
    assert code == 2
    assert "status=timeout exit=2 session=s1" in capsys.readouterr().out


def test_an_unknown_model_fails_with_its_cause_and_no_session(fake_vibe, project, tmp_path, capsys):
    fake = fake_vibe(EXPORT + "export(outcome='usage_error', error={'message': 'Unknown model: x. Available: a, b'}, session_id=None); print('Error: Unknown model: x', flush=True); sys.exit(1)")
    code, text, log = turn(fake, project, tmp_path)
    assert code == 1 and "Unknown model" in text
    assert capsys.readouterr().out.strip() == f"status=failed exit=1 cause=model-unknown log={log}"


def test_any_other_outcome_is_a_failure_named_by_its_outcome(fake_vibe, project, tmp_path, capsys):
    fake = fake_vibe(EXPORT + "export(outcome='max_turns', session_id='s2'); sys.exit(1)")
    code, _, _ = turn(fake, project, tmp_path)
    assert code == 1
    assert "status=failed exit=1 cause=outcome-max_turns session=s2" in capsys.readouterr().out


def test_a_crash_without_an_export_fails_by_its_exit_code(fake_vibe, project, tmp_path, capsys):
    fake = fake_vibe("print('partial work', flush=True); sys.exit(2)")
    code, text, _ = turn(fake, project, tmp_path)
    assert code == 1 and "partial work" in text
    assert "status=failed exit=1 log=" in capsys.readouterr().out


def test_an_export_left_by_an_earlier_turn_is_not_read_as_this_ones(fake_vibe, project, tmp_path, capsys):
    export_dir = tmp_path / "turn.log.export"
    export_dir.mkdir()
    (export_dir / "export.json").write_text(json.dumps({"outcome": "finished", "session_id": "old"}))
    fake = fake_vibe("sys.exit(2)")
    code, _, _ = turn(fake, project, tmp_path)
    assert code == 1
    assert "session=old" not in capsys.readouterr().out


def test_a_turn_that_does_not_end_is_stopped_with_its_group_and_exits_2(fake_vibe, project, tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(vibe_turn, "HARD_STOP_SECONDS", 0)
    pidfile = tmp_path / "pid"
    monkeypatch.setenv("PIDFILE", str(pidfile))
    fake = fake_vibe("open(os.environ['PIDFILE'], 'w').write(str(os.getpid())); time.sleep(60)")
    started = time.time()
    code, _, _ = turn(fake, project, tmp_path, "--timeout", "1")
    assert code == 2 and time.time() - started < 20
    assert "status=timeout" in capsys.readouterr().out
    time.sleep(0.3)
    assert not alive(int(pidfile.read_text()))


def test_the_time_limit_is_passed_to_vibe(fake_vibe, project, tmp_path):
    fake = fake_vibe(EXPORT + "print('ARGV', argv, flush=True); export(outcome='finished')")
    _, text, _ = turn(fake, project, tmp_path, "--timeout", "90")
    assert "'--time-limit', '90'" in text


def test_a_missing_vibe_or_folder_exits_3(fake_vibe, project, tmp_path, capsys):
    log = tmp_path / "turn.log"
    assert vibe_turn.main(["--vibe", str(tmp_path / "nope"), "--dir", str(project), "--out", str(log), "x"]) == 3
    fake = fake_vibe("pass")
    assert vibe_turn.main(["--vibe", str(fake), "--dir", str(tmp_path / "gone"), "--out", str(log), "x"]) == 3
    assert not log.exists()
    err = capsys.readouterr().err
    assert "vibe not found" in err and "project folder not found" in err


def test_the_status_line_is_also_written_to_the_status_file(fake_vibe, project, tmp_path):
    fake = fake_vibe(EXPORT + "export(outcome='finished', session_id='s3')")
    status = tmp_path / "sub" / "turn.status"
    code, _, log = turn(fake, project, tmp_path, "--status-file", str(status))
    assert code == 0
    assert status.read_text() == f"status=done exit=0 session=s3 log={log}\n"
    assert not list(status.parent.glob("*.tmp"))


def test_a_status_file_from_an_earlier_turn_is_removed_when_the_next_starts(fake_vibe, project, tmp_path):
    status = tmp_path / "turn.status"
    status.write_text("status=done exit=0 log=STALE\n")
    fake = fake_vibe("import pathlib; assert not pathlib.Path(os.environ['STATUS']).exists(); print('ok')")
    import os
    os.environ["STATUS"] = str(status)
    try:
        turn(fake, project, tmp_path, "--status-file", str(status))
    finally:
        del os.environ["STATUS"]
    assert "STALE" not in status.read_text()


def test_detach_returns_at_once_and_the_status_file_appears_when_the_turn_ends(fake_vibe, project, tmp_path, capsys):
    fake = fake_vibe(EXPORT + "time.sleep(1); export(outcome='finished', session_id='s4')")
    status = tmp_path / "turn.status"
    log = tmp_path / "turn.log"
    started = time.time()
    code = vibe_turn.main(["--vibe", str(fake), "--dir", str(project), "--out", str(log), "--status-file", str(status), "--detach", "go"])
    assert code == 0 and time.time() - started < 5
    assert capsys.readouterr().out.startswith(f"started status-file={status.resolve()} log={log.resolve()} pid=")
    assert log.exists() and not status.exists()
    wait_until(status.exists)
    assert "status=done exit=0 session=s4" in status.read_text()


def test_detach_without_a_status_file_exits_3(fake_vibe, project, tmp_path, capsys):
    fake = fake_vibe("pass")
    assert vibe_turn.main(["--vibe", str(fake), "--dir", str(project), "--out", str(tmp_path / "l"), "--detach", "go"]) == 3
    assert "--status-file" in capsys.readouterr().err


def test_the_detached_child_is_built_from_parsed_arguments_so_an_abbreviation_cannot_detach_again():
    args = vibe_turn.parse(["--det", "--out", "o.log", "--status-file", "s.status", "--model", "m", "--resume", "r1", "--", "-hello"])
    cmd = vibe_turn.child_command(args)
    assert "--detach" not in cmd and "--det" not in cmd
    assert cmd[-2:] == ["--", "-hello"]
    assert "--resume" in cmd and "--model" not in cmd


def test_sigterm_cancels_the_turn_stops_vibe_and_writes_the_status(fake_vibe, project, tmp_path):
    fake = fake_vibe("open(os.environ['PIDFILE'], 'w').write(str(os.getpid())); time.sleep(60)")
    status = tmp_path / "turn.status"
    log = tmp_path / "turn.log"
    env = {**__import__("os").environ, "PIDFILE": str(tmp_path / "pid")}
    proc = subprocess.run([sys.executable, str(Path(vibe_turn.__file__)), "--vibe", str(fake), "--dir", str(project), "--out", str(log),
                           "--status-file", str(status), "--detach", "go"], capture_output=True, text=True, env=env)
    pid = int(proc.stdout.split("pid=")[1])
    wait_until((tmp_path / "pid").exists)
    worker = int((tmp_path / "pid").read_text())
    __import__("os").kill(pid, signal.SIGTERM)
    wait_until(status.exists)
    assert "status=cancelled exit=4" in status.read_text()
    time.sleep(0.3)
    assert not alive(worker)


@pytest.mark.parametrize("extra", [[], ["--resume", "abc-123"]])
def test_trust_is_passed_only_when_asked_for(extra, fake_vibe, project, tmp_path):
    fake = fake_vibe(EXPORT + "print('ARGV', argv, flush=True); export(outcome='finished')")
    _, text, _ = turn(fake, project, tmp_path, *extra)
    assert "'--trust'" not in text
    _, text, _ = turn(fake, project, tmp_path, "--trust", *extra)
    assert "'--trust'" in text


def test_a_detached_turn_keeps_trust():
    base = ["--detach", "--out", "o.log", "--status-file", "s.status"]
    assert "--trust" in vibe_turn.child_command(vibe_turn.parse([*base, "--trust", "go"]))
    assert "--trust" not in vibe_turn.child_command(vibe_turn.parse([*base, "go"]))
