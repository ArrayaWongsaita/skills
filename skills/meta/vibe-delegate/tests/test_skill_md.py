import re
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPT = (SKILL_DIR / "scripts" / "vibe_turn.py").read_text(encoding="utf-8")


@pytest.fixture
def skill_md() -> str:
    return (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")


def frontmatter(text: str) -> dict:
    block = re.match(r"---\n(.*?)\n---\n", text, re.S).group(1)
    return dict(line.split(": ", 1) for line in block.split("\n"))


def test_frontmatter_names_the_folder_and_says_when_to_use_it(skill_md):
    data = frontmatter(skill_md)
    assert data["name"] == "vibe-delegate" == SKILL_DIR.name
    assert data["description"].startswith("Use when")
    assert len(data["description"]) <= 1024
    assert "vibe" in data["description"]


def test_every_script_the_skill_names_exists(skill_md):
    named = set(re.findall(r"<skill>/(scripts/[\w.]+)", skill_md))
    assert named == {"scripts/vibe_turn.py"}
    assert all((SKILL_DIR / path).is_file() for path in named)


@pytest.mark.parametrize("flag", ["--dir", "--out", "--resume", "--model", "--thinking", "--max-turns", "--max-price", "--timeout", "--status-file", "--detach", "--trust"])
def test_every_flag_the_skill_shows_is_one_the_script_takes(skill_md, flag):
    assert flag in skill_md
    assert f'"{flag}"' in SCRIPT


def test_the_skill_names_the_default_model_and_thinking(skill_md):
    assert "deepseek-v4-1-flash-1017" in skill_md and "`max`" in skill_md


def test_the_skill_says_the_default_is_an_older_release_and_which_workers_run_the_newer_one(skill_md):
    line = next(line for line in skill_md.splitlines() if "DeepSeek-V4.1-Flash-1214" in line)
    assert "Invalid model" in line and "`opencode-delegate`" in line and "`cmd-delegate`" in line


def test_the_skill_says_vibe_picks_the_session_id_and_resume_takes_no_model(skill_md):
    assert "session=<id>" in skill_md and "--resume" in skill_md
    assert "--model only applies to a new session" in skill_md


def test_the_skill_says_to_check_the_work_itself(skill_md):
    assert "Check its work yourself" in skill_md
    assert "export.json" in skill_md


def test_the_skill_shows_how_to_start_wait_for_and_cancel_a_detached_turn(skill_md):
    for needle in ("--detach", "status file", "kill -TERM", "status=cancelled", ".err"):
        assert needle in skill_md, needle


def test_the_skill_stops_only_the_server_listening_on_a_port(skill_md):
    assert "lsof -ti tcp:<port> -sTCP:LISTEN" in skill_md
    assert not re.search(r"lsof -ti tcp:<port>`", skill_md)


def test_the_skill_has_the_reporting_section(skill_md):
    assert "## Reporting problems with this skill" in skill_md


def row(skill_md: str, needle: str) -> str:
    return next(line for line in skill_md.splitlines() if line.startswith("|") and needle in line)


def test_the_skill_says_agents_md_is_read_only_in_a_trusted_folder(skill_md):
    message = skill_md.split("## The message")[1].split("\n## ")[0]
    assert "only in a folder it trusts" in message and "--trust" in message
    assert "inside the folder it was copied from" in skill_md


def test_a_provider_failure_has_its_own_row_that_starts_a_new_session(skill_md):
    line = row(skill_md, "cause=outcome-infrastructure_failure")
    assert "partly done" in line and "new session" in line and "not `--resume`" in line


def test_the_two_rounds_give_turn_limits_and_tell_the_planner_to_stop(skill_md):
    rounds = skill_md.split("## Two rounds")[1].split("\n## ")[0]
    assert "--max-turns 60" in rounds and "write the plan once" in rounds and "outcome-turn_limit" in rounds


def test_long_work_is_split_and_a_stalled_turn_is_described(skill_md):
    section = skill_md.split("## Long work")[1].split("\n## ")[0]
    assert "new session" in section and "stalled" in section and "kill -TERM" in section


def test_the_skill_knows_turbopack_does_not_follow_a_linked_node_modules(skill_md):
    assert "next dev --webpack" in row(skill_md, "Could not find the Next.js package")
