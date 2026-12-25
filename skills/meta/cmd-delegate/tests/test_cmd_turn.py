import json
import os
import signal
import subprocess
import sys
from pathlib import Path

import pytest

import cmd_turn
from conftest import alive, wait_until

FINISHED = "start(); result(sessionId='abc-123')"
DEFAULT_ARGV = [
    "-p", "--yolo", "--skip-onboarding", "--no-auto-update", "--output-format", "json", "--verbose",
    "--model", "deepseek/deepseek-v4.1-flash", "--effort", "max",
]


def turn(fake, project, tmp_path, *extra, message="do the thing"):
    log = tmp_path / "turn.log"
    code = cmd_turn.main(["--cmd", str(fake), "--dir", str(project), "--out", str(log), *extra, message])
    return code, log.read_text(encoding="utf-8"), log


def argv_sent(fake_cmd, project, tmp_path, *extra) -> list[str]:
    fake = fake_cmd("open('argv.json', 'w').write(json.dumps(argv)); " + FINISHED)
    assert turn(fake, project, tmp_path, *extra)[0] == 0
    return json.loads((project / "argv.json").read_text())


def test_a_new_turn_runs_cmd_headless_with_deepseek_flash_at_max(fake_cmd, project, tmp_path, capsys):
    assert argv_sent(fake_cmd, project, tmp_path) == DEFAULT_ARGV
    assert capsys.readouterr().out.strip() == f"status=done exit=0 session=abc-123 log={tmp_path / 'turn.log'}"


def test_model_effort_and_max_turns_replace_or_add_to_the_defaults(fake_cmd, project, tmp_path):
    sent = argv_sent(fake_cmd, project, tmp_path, "--model", "other/model", "--effort", "high", "--max-turns", "7")
    assert sent == DEFAULT_ARGV[:7] + ["--model", "other/model", "--effort", "high", "--max-turns", "7"]


def test_a_resumed_turn_sends_the_session_and_keeps_model_and_effort(fake_cmd, project, tmp_path):
    assert argv_sent(fake_cmd, project, tmp_path, "--resume", "abc-123") == DEFAULT_ARGV + ["--resume", "abc-123"]


def test_the_message_arrives_whole_on_stdin(fake_cmd, project, tmp_path):
    fake = fake_cmd("open('got.txt', 'w').write(sys.stdin.read()); " + FINISHED)
    turn(fake, project, tmp_path, message="--do it\nline two")
    assert (project / "got.txt").read_text() == "--do it\nline two"
    assert (tmp_path / "turn.log.prompt").read_text() == "--do it\nline two"


def test_cmd_runs_in_the_project_folder_and_pwd_says_so(fake_cmd, project, tmp_path):
    fake = fake_cmd("open('where.json', 'w').write(json.dumps([os.getcwd(), os.environ['PWD']])); " + FINISHED)
    turn(fake, project, tmp_path)
    assert json.loads((project / "where.json").read_text()) == [str(project.resolve())] * 2


@pytest.mark.parametrize("code, cause", [
    (3, "not-logged-in"), (4, "permission-denied"), (5, "rate-limit"), (6, "network"), (7, "server-error"),
    (8, "max-turns"), (9, "no-response"), (10, "no-credits"), (130, "interrupted"),
])
def test_an_exit_code_names_the_cause(code, cause, fake_cmd, project, tmp_path, capsys):
    fake = fake_cmd(f"start(); result('error'); sys.exit({code})")
    assert turn(fake, project, tmp_path)[0] == 1
    assert f"status=failed exit=1 cause={cause} session=abc-123 log=" in capsys.readouterr().out


@pytest.mark.parametrize("printed, cause", [
    ('Error: unknown model "x".', " cause=model-unknown"),
    ('Unknown effort "x". Supported: off, low, high, max.', " cause=effort-unknown"),
    ('Error: No session "x" found to resume.', " cause=session-unknown"),
    ("Error: something else", ""),
])
def test_an_exit_1_is_named_by_what_cmd_printed(printed, cause, fake_cmd, project, tmp_path, capsys):
    fake = fake_cmd(f"print({printed!r}, file=sys.stderr); sys.exit(1)")
    code, text, log = turn(fake, project, tmp_path)
    assert code == 1 and printed in text
    assert capsys.readouterr().out.strip() == f"status=failed exit=1{cause} log={log}"


def test_exit_0_without_a_result_line_is_a_failure(fake_cmd, project, tmp_path, capsys):
    assert turn(fake_cmd("start()"), project, tmp_path)[0] == 1
    assert "status=failed exit=1 cause=no-result session=abc-123" in capsys.readouterr().out


def test_exit_0_with_an_error_result_is_a_failure(fake_cmd, project, tmp_path):
    code, text, _ = turn(fake_cmd("start(); result('error', error='it broke')"), project, tmp_path)
    assert code == 1 and "it broke" in text


def test_the_log_shows_the_tool_calls_and_the_answer(fake_cmd, project, tmp_path):
    fake = fake_cmd("""
        start()
        event('tool_queued', toolName='shell_command', input={'command': 'ls -la'})
        event('tool_queued', toolName='read_file', input={'path': 'a.txt'})
        result(finalText='All done here.')
    """)
    _, text, log = turn(fake, project, tmp_path)
    assert "[tool] shell_command: ls -la\n" in text
    assert "[tool] read_file" in text and "a.txt" in text
    assert "All done here.\n" in text
    assert text.rstrip().splitlines()[-1] == f"[cmd_turn] status=done exit=0 session=abc-123 log={log}"
    assert "run_start" not in text and "run_start" in (tmp_path / "turn.log.events.jsonl").read_text()


def test_a_short_answer_is_in_the_log_even_when_cmd_printed_the_same_letters(fake_cmd, project, tmp_path):
    _, text, _ = turn(fake_cmd("start(); print('token refreshed', file=sys.stderr); result(finalText='ok')"), project, tmp_path)
    assert "\nok\n" in text


def test_the_log_stays_fresh_while_the_model_only_thinks(fake_cmd, project, tmp_path):
    # The worker makes the log look old, then only thinks: the log must become fresh again before the turn ends.
    log = tmp_path / "turn.log"
    fake = fake_cmd(f"""
        start(); time.sleep(0.5)
        os.utime({str(log)!r}, (1, 1))
        event('thinking_delta', delta='hm')
        time.sleep(1)
        open('mtime', 'w').write(str(os.path.getmtime({str(log)!r})))
        result()
    """)
    turn(fake, project, tmp_path)
    assert float((project / "mtime").read_text()) > 1


def test_lines_that_are_not_events_are_skipped(fake_cmd, project, tmp_path):
    fake = fake_cmd("""
        print('not json'); print('[]'); print('{"type": "event", "event": null}'); print('{"type": "event"}')
        event('tool_queued', toolName='x', input=None)
        start()
        sys.stdout.write(json.dumps({'type': 'result', 'subtype': 'success', 'finalText': 'fine'}))
    """)
    code, text, _ = turn(fake, project, tmp_path)
    assert code == 0 and "fine" in text


def test_events_of_an_earlier_turn_are_not_read(fake_cmd, project, tmp_path, capsys):
    (tmp_path / "turn.log.events.jsonl").write_text(
        '{"type":"event","event":{"type":"run_start","sessionId":"OLD"}}\n{"type":"result","subtype":"success","sessionId":"OLD"}\n')
    assert turn(fake_cmd("sys.exit(1)"), project, tmp_path)[0] == 1
    assert "session=" not in capsys.readouterr().out


@pytest.mark.parametrize("message", ["", "  \n"])
def test_an_empty_message_exits_3_before_anything_starts(message, fake_cmd, project, tmp_path, capsys):
    log = tmp_path / "turn.log"
    assert cmd_turn.main(["--cmd", str(fake_cmd(FINISHED)), "--dir", str(project), "--out", str(log), message]) == 3
    assert "message is empty" in capsys.readouterr().err and not log.exists()


def test_a_missing_cmd_or_folder_exits_3(fake_cmd, project, tmp_path, capsys):
    log = tmp_path / "turn.log"
    assert cmd_turn.main(["--cmd", str(tmp_path / "nope"), "--dir", str(project), "--out", str(log), "x"]) == 3
    assert cmd_turn.main(["--cmd", str(fake_cmd("pass")), "--dir", str(tmp_path / "gone"), "--out", str(log), "x"]) == 3
    assert not log.exists()
    err = capsys.readouterr().err
    assert "cmd not found" in err and "project folder not found" in err


# A worker that runs a command the way cmd does, in a process group of its own, and then waits for it.
BUSY = """
start()
child = subprocess.Popen({child}, start_new_session=True)
open('pids.tmp', 'w').write(json.dumps([os.getpid(), child.pid])); os.rename('pids.tmp', 'pids')
time.sleep(60)
"""
SLEEPER = "['sleep', '60']"
STUBBORN = "[sys.executable, '-c', 'import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)']"


def gone(project) -> bool:
    return not any(alive(pid) for pid in json.loads((project / "pids").read_text()))


@pytest.mark.parametrize("child", [SLEEPER, STUBBORN])
def test_a_timeout_stops_cmd_and_the_command_it_was_running(child, fake_cmd, project, tmp_path, capsys):
    fake = fake_cmd(BUSY.format(child=child))
    code, _, log = turn(fake, project, tmp_path, "--timeout", "1")
    assert code == 2
    assert capsys.readouterr().out.strip() == f"status=timeout exit=2 session=abc-123 log={log}"
    wait_until(lambda: gone(project), 3)


def detached(fake, project, tmp_path) -> tuple[int, Path]:
    status = tmp_path / "turn.status"
    started = subprocess.run(
        [sys.executable, cmd_turn.__file__, "--cmd", str(fake), "--dir", str(project), "--out", str(tmp_path / "turn.log"),
         "--status-file", str(status), "--detach", "go"], capture_output=True, text=True, check=True)
    return int(started.stdout.split("pid=")[1]), status


@pytest.mark.parametrize("sent", [signal.SIGTERM, signal.SIGINT])
def test_a_signal_cancels_the_turn_and_stops_what_it_was_running(sent, fake_cmd, project, tmp_path):
    pid, status = detached(fake_cmd(BUSY.format(child=SLEEPER)), project, tmp_path)
    wait_until((project / "pids").exists)
    os.kill(pid, sent)
    wait_until(status.exists)
    assert status.read_text() == f"status=cancelled exit=4 session=abc-123 log={(tmp_path / 'turn.log').resolve()}\n"
    wait_until(lambda: gone(project), 3)


def test_the_status_line_is_also_written_to_the_status_file(fake_cmd, project, tmp_path):
    status = tmp_path / "sub" / "turn.status"
    _, _, log = turn(fake_cmd(FINISHED), project, tmp_path, "--status-file", str(status))
    assert status.read_text() == f"status=done exit=0 session=abc-123 log={log}\n"
    assert not list(status.parent.glob("*.tmp"))


def test_a_status_file_from_an_earlier_turn_is_gone_while_the_next_runs(fake_cmd, project, tmp_path):
    status = tmp_path / "turn.status"
    status.write_text("status=done exit=0 log=STALE\n")
    fake = fake_cmd(f"open('seen', 'w').write(str(os.path.exists({str(status)!r}))); " + FINISHED)
    turn(fake, project, tmp_path, "--status-file", str(status))
    assert (project / "seen").read_text() == "False"
    assert "STALE" not in status.read_text()


def test_detach_returns_at_once_and_the_status_file_appears_when_the_turn_ends(fake_cmd, project, tmp_path, capsys):
    fake = fake_cmd("start(); time.sleep(1); result()")
    status, log = tmp_path / "turn.status", tmp_path / "turn.log"
    code = cmd_turn.main(["--cmd", str(fake), "--dir", str(project), "--out", str(log), "--status-file", str(status), "--detach", "go"])
    assert code == 0 and log.exists() and not status.exists()
    assert capsys.readouterr().out.startswith(f"started status-file={status.resolve()} log={log.resolve()} pid=")
    wait_until(status.exists)
    assert "status=done exit=0 session=abc-123" in status.read_text()


def test_detach_without_a_status_file_exits_3(fake_cmd, project, tmp_path, capsys):
    log = tmp_path / "turn.log"
    assert cmd_turn.main(["--cmd", str(fake_cmd("pass")), "--dir", str(project), "--out", str(log), "--detach", "go"]) == 3
    assert "--status-file" in capsys.readouterr().err and not log.exists()


def test_the_detached_child_gets_every_parsed_argument_but_detach():
    args = cmd_turn.parse(["--det", "--out", "o.log", "--status-file", "s.status", "--model", "m", "--effort", "low", "--resume", "r1",
                           "--max-turns", "9", "--timeout", "5", "--", "-hello"])
    cmd = cmd_turn.child_command(args)
    assert "--detach" not in cmd and "--det" not in cmd
    again = cmd_turn.parse(cmd[2:])
    assert (again.model, again.effort, again.resume, again.max_turns, again.timeout, again.message) == ("m", "low", "r1", 9, 5.0, "-hello")
