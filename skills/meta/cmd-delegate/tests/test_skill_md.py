import re
from pathlib import Path

import pytest

import cmd_turn

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPT = (SKILL_DIR / "scripts" / "cmd_turn.py").read_text(encoding="utf-8")
CAUSES = [*cmd_turn.EXIT_CAUSES.values(), *(name for name, _ in cmd_turn.MESSAGE_CAUSES), "no-result", "not-started", "script-error"]


@pytest.fixture
def skill_md() -> str:
    return (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")


def section(text: str, heading: str) -> str:
    return text.split(f"\n## {heading}")[1].split("\n## ")[0]


def test_frontmatter_names_the_folder_and_says_when_to_use_it(skill_md):
    block = re.match(r"---\n(.*?)\n---\n", skill_md, re.S).group(1)
    data = dict(line.split(": ", 1) for line in block.split("\n"))
    assert data["name"] == "cmd-delegate" == SKILL_DIR.name
    assert data["description"].startswith("Use when") and len(data["description"]) <= 1024
    assert "Command Code" in data["description"] and "`cmd -p`" in data["description"]


def test_every_script_the_skill_names_exists(skill_md):
    assert set(re.findall(r"<skill>/(scripts/[\w.]+)", skill_md)) == {"scripts/cmd_turn.py"}
    assert (SKILL_DIR / "scripts" / "cmd_turn.py").is_file()


def test_the_usage_block_shows_the_flags_the_script_takes(skill_md):
    usage = section(skill_md, "One turn").split("```")[1]
    taken = set(re.findall(r'add_argument\("(--[\w-]+)"', SCRIPT)) - {"--cmd"}
    assert set(re.findall(r"--[\w-]+", usage)) == taken


def test_the_usage_block_ends_the_flags_before_the_message(skill_md):
    assert '-- "<message>"' in section(skill_md, "One turn").split("```")[1]  # or a message such as "-v" is taken for a flag


def test_the_skill_says_which_job_can_outlive_a_cancel(skill_md):
    assert "`&`" in section(skill_md, "One turn")


def test_the_skill_names_the_default_model_and_effort(skill_md):
    assert cmd_turn.DEFAULT_MODEL in skill_md and f"`{cmd_turn.DEFAULT_EFFORT}`" in skill_md


def test_the_skill_says_the_default_id_follows_the_latest_release(skill_md):
    line = next(line for line in skill_md.splitlines() if "The default model is" in line)
    assert "DeepSeek-V4.1-Flash-1214" in line and "no date" in line


@pytest.mark.parametrize("cause", CAUSES)
def test_every_cause_has_a_row_that_says_what_to_do(cause, skill_md):
    rows = [line for line in section(skill_md, "When it goes wrong").splitlines() if line.startswith("|")]
    assert any(f"`{cause}`" in row for row in rows)


def test_the_skill_says_where_the_worker_may_run(skill_md):
    keep = section(skill_md, "Hand it a task, or keep it")
    assert "--yolo" in keep and "scratch copy" in keep and "never the user's only copy" in keep


def test_the_skill_says_to_check_the_work_itself(skill_md):
    assert ".events.jsonl" in section(skill_md, "Check its work yourself")


def test_the_skill_shows_how_to_start_wait_for_and_cancel_a_detached_turn(skill_md):
    for needle in ("--detach", "status file", "kill -TERM", "status=cancelled", ".err"):
        assert needle in section(skill_md, "One turn"), needle


def test_long_work_is_split_and_a_stalled_turn_is_described(skill_md):
    long = section(skill_md, "Long work")
    assert "new session" in long and "stalled" in long


def test_the_skill_stops_only_the_server_listening_on_a_port(skill_md):
    assert "lsof -ti tcp:<port> -sTCP:LISTEN" in skill_md
    assert not re.search(r"lsof -ti tcp:<port>`", skill_md)


def test_the_skill_has_the_reporting_section(skill_md):
    assert "## Reporting problems with this skill" in skill_md
