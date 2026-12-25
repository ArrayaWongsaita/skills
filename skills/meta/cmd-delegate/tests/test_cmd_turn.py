import json

import pytest

import cmd_turn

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
