import json
import shutil
from pathlib import Path

import pytest

import models

ANSWER = "event(type='result', subtype='success', result='สวัสดี', session_id='s-1', total_cost_usd=0.5)"


@pytest.fixture
def project(tmp_path):
    folder = tmp_path / "run" / "project"
    folder.mkdir(parents=True)
    return folder


def recorded(project) -> dict:
    """What the stand-in was called with."""
    return json.loads((project / "call.json").read_text(encoding="utf-8"))


RECORD = "Path('call.json').write_text(json.dumps({'argv': argv, 'said': said, 'env': dict(os.environ)}))"


def test_a_test_without_a_stand_in_does_not_reach_a_real_model(project, tmp_path, tmp_path_factory):
    for program in ("claude", "cmd"):  # first of all: when this is wrong, the lines below would use up the owner's plan
        assert tmp_path_factory.getbasetemp() in Path(shutil.which(program)).parents, program
    assert "no test may reach a real model" in models.claude_turn(project, tmp_path / "1.log", "x").note
    assert models.cheap_turn(project, tmp_path / "user.log", "x") == ""


def test_the_first_message_opens_a_session_and_the_next_one_goes_on_in_it(stand_in, project, tmp_path):
    claude = stand_in("claude", RECORD, ANSWER)
    first = models.claude_turn(project, tmp_path / "1.log", "งานใหม่", program=claude)
    assert (first.text, first.session, first.cost) == ("สวัสดี", "s-1", 0.5)
    call = recorded(project)
    assert call["said"] == "งานใหม่" and "--session-id" in call["argv"] and "--resume" not in call["argv"]
    models.claude_turn(project, tmp_path / "2.log", "ต่อเลย", first.session, program=claude)
    argv = recorded(project)["argv"]
    assert argv[argv.index("--resume") + 1] == "s-1" and "--session-id" not in argv


def test_a_turn_tells_which_tools_were_used_and_keeps_the_log(stand_in, project, tmp_path):
    claude = stand_in("claude", """
        event(type='assistant', message={'content': [{'type': 'text', 'text': 'x'},
              {'type': 'tool_use', 'name': 'Write', 'input': {'file_path': '/p/brief.md', 'content': 'long'}}]})
        event(type='assistant', message={'content': [{'type': 'tool_use', 'name': 'Bash', 'input': {'command': 'ls'}}]})
    """, ANSWER)
    turn = models.claude_turn(project, tmp_path / "1.log", "x", program=claude)
    assert turn.tools == ["Write /p/brief.md", "Bash ls"]
    assert "brief.md" in (tmp_path / "1.log").read_text(encoding="utf-8")


def test_a_limit_is_not_taken_for_an_answer(stand_in, project, tmp_path):
    claude = stand_in("claude", "event(type='result', subtype='success', is_error=True, result='You have hit your limit', session_id='s-1')")
    turn = models.claude_turn(project, tmp_path / "1.log", "x", program=claude)
    assert turn.text == "" and "hit your limit" in turn.note


def test_a_crash_and_a_long_wait_give_no_text_and_say_why(stand_in, project, tmp_path):
    crash = models.claude_turn(project, tmp_path / "1.log", "x", program=stand_in("crash", "sys.exit('no such model')"))
    assert crash.text == "" and "no such model" in crash.note
    slow = models.claude_turn(project, tmp_path / "2.log", "x", program=stand_in("slow", "time.sleep(20)"), timeout=1)
    assert slow.text == "" and "1 second" in slow.note


def test_without_the_skill_superpowers_is_off_and_a_session_that_has_it_does_not_count(stand_in, project, tmp_path):
    clean = stand_in("clean", RECORD, "event(type='system', subtype='init', plugins=[], skills=['pdf'])", ANSWER)
    assert models.claude_turn(project, tmp_path / "1.log", "x", plain=True, program=clean).text == "สวัสดี"
    argv = recorded(project)["argv"]
    assert json.loads(argv[argv.index("--settings") + 1]) == {"enabledPlugins": {"superpowers@claude-plugins-official": False}}
    loaded = stand_in("loaded", "event(type='system', subtype='init', plugins=[{'name': 'superpowers'}], skills=[])", ANSWER)
    turn = models.claude_turn(project, tmp_path / "2.log", "x", plain=True, program=loaded)
    assert turn.text == "" and "superpowers" in turn.note
    assert models.claude_turn(project, tmp_path / "3.log", "x", program=loaded).text == "สวัสดี"


def test_only_a_session_that_builds_may_run_any_command(stand_in, project, tmp_path):
    claude = stand_in("claude", RECORD, ANSWER)

    def allowed(**how) -> list[str]:
        models.claude_turn(project, tmp_path / "1.log", "x", program=claude, **how)
        argv = recorded(project)["argv"]
        return argv[argv.index("--allowedTools") + 1].split(",")

    assert "Bash" not in allowed() and "Bash(ls *)" in allowed()
    assert "Bash" in allowed(build=True)


def test_claude_gets_no_key_of_the_owner_and_no_login_for_github(stand_in, project, tmp_path, monkeypatch):
    for name in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN"):
        monkeypatch.setenv(name, "made-up")
    models.claude_turn(project, tmp_path / "1.log", "x", program=stand_in("claude", RECORD, ANSWER))
    environ = recorded(project)["env"]
    assert "made-up" not in environ.values()
    assert list(Path(environ["GH_CONFIG_DIR"]).iterdir()) == []  # gh finds no login there


def test_the_cheap_model_answers_through_cmd_turn(stand_in, project, tmp_path):
    cmd = stand_in("cmd", """
        event(type='event', event={'type': 'run_start', 'sessionId': 'c-1'})
        event(type='result', subtype='success', finalText='ฉันได้ยินว่า ' + said)
    """)
    assert models.cheap_turn(project, tmp_path / "user.log", "ลองดู", program=cmd) == "ฉันได้ยินว่า ลองดู"


def test_a_cheap_model_that_fails_gives_nothing_and_not_its_last_answer(stand_in, project, tmp_path):
    log = tmp_path / "judge.log"
    assert models.cheap_turn(project, log, "x", program=stand_in("cmd", "event(type='result', subtype='success', finalText='เดิม')")) == "เดิม"
    assert models.cheap_turn(project, log, "x", program="no such program") == ""
    assert models.cheap_turn(project, log, "x", program=stand_in("cmd", "sys.exit(3)")) == ""


def test_one_message_goes_to_a_new_session_that_may_build(stand_in, project, capsys):
    claude = stand_in("claude", RECORD, "event(type='assistant', message={'content': [{'type': 'tool_use', 'name': 'Bash', 'input': {'command': 'git commit'}}]})", ANSWER)
    assert models.main([str(project.parent), "Build it.", "--claude", claude]) == 0
    printed = capsys.readouterr().out
    assert "สวัสดี" in printed and "Bash git commit" in printed
    call = recorded(project)
    assert call["said"] == "Build it." and "Bash" in call["argv"][call["argv"].index("--allowedTools") + 1].split(",")
    assert (project.parent.parent / "run.logs" / "build.log").is_file()
