import re
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture
def skill_md() -> str:
    return (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")


def frontmatter(text: str) -> dict:
    block = re.match(r"---\n(.*?)\n---\n", text, re.S).group(1)
    return dict(line.split(": ", 1) for line in block.split("\n"))


def test_frontmatter_names_the_folder_and_says_when_to_use_it(skill_md):
    data = frontmatter(skill_md)
    assert data["name"] == "opencode-delegate" == SKILL_DIR.name
    assert data["description"].startswith("Use when")
    assert len(data["description"]) <= 1024
    assert "waiting for N background job" in data["description"]


def test_every_script_the_skill_names_exists(skill_md):
    named = set(re.findall(r"<skill>/(scripts/[\w.]+)", skill_md))
    assert named == {"scripts/opencode_turn.py"}
    assert all((SKILL_DIR / path).is_file() for path in named)


@pytest.mark.parametrize("flag", ["--dir", "--session", "--out", "--model", "--title", "--archived", "--grace", "--timeout", "--status-file", "--detach"])
def test_every_flag_the_skill_shows_is_one_the_script_takes(skill_md, flag):
    assert flag in skill_md
    assert f'"{flag}"' in (SKILL_DIR / "scripts" / "opencode_turn.py").read_text(encoding="utf-8")


def test_the_skill_says_what_a_session_id_looks_like(skill_md):
    assert "starts with `ses`" in skill_md and "ses_fixlogin01" in skill_md


def test_the_session_flag_help_gives_the_format(capsys):
    import opencode_turn

    with pytest.raises(SystemExit):
        opencode_turn.parse(["--help"])
    assert "ses_fixlogin01" in capsys.readouterr().out


def test_the_skill_says_to_check_the_work_itself(skill_md):
    assert "Check its work yourself" in skill_md
    assert "opencode session export" in skill_md


def test_the_skill_warns_that_opencode_follows_PWD(skill_md):
    assert "$PWD" in skill_md


def test_the_skill_says_a_detached_server_outlives_the_turn(skill_md):
    assert "nohup" in skill_md and "outlives the turn" in skill_md


def test_the_skill_no_longer_tells_the_reader_to_wait_for_the_harness_to_report(skill_md):
    assert "read `<log>` when it reports" not in skill_md


def test_the_skill_shows_how_to_start_wait_for_and_cancel_a_detached_turn(skill_md):
    for needle in ("--detach", "status file", "kill -TERM", "status=cancelled", ".err"):
        assert needle in skill_md, needle


def test_the_skill_says_a_failed_turn_with_a_cause_may_be_finished(skill_md):
    assert "cause=input-cancelled" in skill_md and "cause=connection-reset" in skill_md
    assert "read the files" in skill_md


def test_the_skill_stops_only_the_server_listening_on_a_port(skill_md):
    assert "lsof -ti tcp:<port> -sTCP:LISTEN" in skill_md
    assert not re.search(r"lsof -ti tcp:<port>`", skill_md)  # never the bare form, which matches connected processes too


def test_the_skill_names_the_default_model(skill_md):
    assert "opencode-go/deepseek-v4.1-flash#max" in skill_md


def test_the_skill_says_the_default_id_follows_the_latest_release(skill_md):
    line = next(line for line in skill_md.splitlines() if "The script's default is" in line)
    assert "DeepSeek-V4.1-Flash-1214" in line and "no date" in line


def row(skill_md: str, needle: str) -> str:
    return next(line for line in skill_md.splitlines() if line.startswith("|") and needle in line)


def test_a_dropped_connection_can_come_at_any_point_and_is_continued_in_the_same_session(skill_md):
    line = row(skill_md, "cause=connection-reset")
    assert "at any point" in line and "same `--session`" in line


def test_the_skill_knows_the_error_after_a_cancelled_turn(skill_md):
    assert "once more" in row(skill_md, "Session interrupted: user")


def test_the_skill_knows_turbopack_does_not_follow_a_linked_node_modules(skill_md):
    assert "next dev --webpack" in row(skill_md, "Could not find the Next.js package")
