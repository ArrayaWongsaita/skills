import re
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1]
ROOT = SKILL.parents[2]


def read(name):
    return (SKILL / name).read_text(encoding="utf-8")


def test_only_the_user_starts_it():
    front = dict(line.split(": ", 1) for line in read("SKILL.md").split("---\n")[1].strip().split("\n"))
    assert front["name"] == SKILL.name
    assert front["disable-model-invocation"] == "true"
    assert "Only the user starts" in front["description"] and len(front["description"]) <= 1024


@pytest.mark.parametrize("page", ["SKILL.md", "references/with-foreman.md"])
def test_every_flag_named_exists(page):
    help_text = subprocess.run([sys.executable, SKILL / "scripts" / "advise.py", "--help"],
                               capture_output=True, text=True).stdout
    for flag in set(re.findall(r"(?<![\w-])--[a-z][a-z-]+", read(page))):
        assert flag in help_text, flag


def test_linked_files_exist():
    for path in re.findall(r"`(?:<skill>/)?((?:scripts|references)/[\w.-]+)`?", read("SKILL.md")):
        assert (SKILL / path).is_file(), path


def test_command_uses_a_quoted_heredoc_and_the_longest_timeout_of_each_program():
    text = read("SKILL.md")
    assert "<<'QUESTION'" in text
    assert "`timeout` 600000" in text and "`timeout_seconds` 300" in text


def test_every_cause_is_explained():
    code = read("scripts/advise.py") + read("scripts/ask_claude.py")
    causes = {"not-turned-on", "no-session", "no-question", "limit", "raise-needs-user", "claude-not-found",
              "not-logged-in", "usage-limit", "wrong-model", "wrong-tools", "no-answer", "git-failed", "files-failed"}
    for cause in causes:
        assert f'"{cause}"' in code and f"`{cause}`" in read("SKILL.md"), cause


def test_foreman_page_names_only_what_foreman_has():
    foreman = "".join(p.read_text(encoding="utf-8") for p in (SKILL.parent / "foreman").rglob("*.md"))
    page = read("references/with-foreman.md")
    for name in ("brief.md", "progress.md", "decisions.md", "blocked", "One worker turn at a time"):
        assert name in page and name in foreman, name


def test_agents_md_lists_the_test_command():
    assert "pytest skills/meta/claude-advisor/tests -q" in (ROOT / "AGENTS.md").read_text(encoding="utf-8")


def test_the_skill_is_short_enough_to_follow():
    assert len(read("SKILL.md").splitlines()) <= 120


def test_stop_always_holds():
    assert "whatever it says" not in read("SKILL.md")
    assert "`stop` always holds" in read("SKILL.md")
