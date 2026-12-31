import re

from conftest import SKILL_DIR

MAX_WORDS = 1300


def skill() -> str:
    path = SKILL_DIR / "SKILL.md"
    assert path.is_file(), "there is no SKILL.md yet"
    return path.read_text(encoding="utf-8")


def section(heading: str) -> str:
    """The text under one heading, up to the next one."""
    return re.split(r"^## ", skill().split(f"## {heading}", 1)[1], maxsplit=1, flags=re.M)[0]


def test_only_the_user_starts_it_and_by_its_name():
    fields = dict(line.split(": ", 1) for line in re.match(r"---\n(.*?)\n---\n", skill(), re.S).group(1).split("\n"))
    assert fields["name"] == SKILL_DIR.name == "consultant"
    assert fields["description"].startswith("Use when the user calls it by name")
    assert len(fields["description"]) <= 1024
    assert fields["disable-model-invocation"] == "true"


def test_every_step_that_the_text_names_exists():
    steps = re.findall(r"^## (\d)\. ", skill(), re.M)
    assert steps == list("123456")
    assert set(re.findall(r"\bsteps? (\d)", skill())) <= set(steps)


def test_the_wiki_is_read_before_the_choice_that_can_skip_step_1():
    text = skill()
    assert text.index("Read the wiki") < text.index("| The work |") < text.index("## 1. ")


def test_the_amount_of_talk_depends_on_the_work():
    text = section("Before your first message")
    table = [line for line in text.split("\n") if line.startswith("|")]
    small, with_model, the_rest = [[cell.strip() for cell in line.strip("|").split("|")] for line in table[2:]]
    assert "Take the first row that fits" in text
    assert small[0].startswith("for fun") and "one sample" in small[1] and "without a brief" in small[2]
    assert "model" in with_model[0] and "one sample" in with_model[1] and with_model[2] == "step 5"
    assert the_rest[0] == "anything else" and "step 1" in the_rest[1] and the_rest[2] == "step 5"
    assert "for real" not in with_model[0]  # nobody knows it before the first answer when AGENTS.md does not say it


def test_the_final_message_starts_a_session_that_only_builds():
    assert "Build what `.consult/<slug>/brief.md` says. It is agreed, so no new design talk." in section("5. ")


def test_the_builder_is_told_what_only_the_brief_can_tell():
    builder = section("5. ").split("For the builder\" always has", 1)[1].split("\n\n")[0]
    assert "leave `.consult/` out of your commits" in builder
    assert "call `/consultant` again to close the job" in builder


def test_the_list_of_problems_outlives_the_folder_that_closing_deletes():
    assert "delete `.consult/<slug>/`" in section("6. ")
    assert "`.consult/skill-problems.md`" in section("Reporting problems with this skill")


def test_it_is_short_and_keeps_nothing_in_the_home_folder():
    assert len(skill().split()) <= MAX_WORDS
    assert "~/" not in skill()
