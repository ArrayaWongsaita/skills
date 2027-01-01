import json
import re
import shlex
import subprocess
import sys

import pytest

import wiki
from conftest import SKILL_DIR

REFERENCES = ("references/start.md", "references/pages.md")


def text(name: str) -> str:
    return (SKILL_DIR / name).read_text(encoding="utf-8")


@pytest.fixture
def everything() -> str:
    """SKILL.md and its references, as one text."""
    return "\n".join(text(name) for name in ("SKILL.md", *REFERENCES))


def usage(script: str) -> str:
    """What a script prints about its own use."""
    result = subprocess.run([sys.executable, str(SKILL_DIR / script), "--help"], capture_output=True, text=True, encoding="utf-8")
    return result.stdout + result.stderr


def test_the_frontmatter_names_the_folder_and_says_when_to_use_it():
    fields = dict(line.split(": ", 1) for line in re.match(r"---\n(.*?)\n---\n", text("SKILL.md"), re.S).group(1).split("\n"))
    assert fields["name"] == SKILL_DIR.name == "project-wiki"
    assert fields["description"].startswith("Use when")
    assert len(fields["description"]) <= 1024


def test_both_references_are_linked_and_there_are_no_others():
    assert set(re.findall(r"references/[\w-]+\.md", text("SKILL.md"))) == set(REFERENCES)
    assert {f"references/{path.name}" for path in (SKILL_DIR / "references").iterdir()} == set(REFERENCES)


def test_every_script_command_and_flag_in_the_texts_exists(everything):
    assert set(re.findall(r"<skill>/(scripts/[\w.]+)", everything)) == {"scripts/setup.py"}
    known = set(re.findall(r"wiki\.py ([a-z]+)", usage("template/wiki.py")))
    named = set(re.findall(r"wiki\.py ([a-z]+)", everything))
    assert {"for", "check", "checked"} == known and named <= known
    flags = set(re.findall(r"`(--[a-z-]+)", everything))
    assert flags == {"--name", "--local"} and all(flag in usage("scripts/setup.py") for flag in flags)


def test_the_limits_in_the_texts_are_those_of_the_script(everything):
    limits = {"words": wiki.MAX_WORDS, "characters": wiki.MAX_SUMMARY, "days": wiki.MAX_AGE_DAYS}
    for unit, limit in limits.items():
        assert {int(number) for number in re.findall(rf"(\d+) {unit}", everything)} == {limit}, unit


def test_the_example_page_passes_the_script(project):
    examples = re.findall(r"^```markdown\n(---\n.*?)^```$", text("references/pages.md"), re.S | re.M)
    assert len(examples) == 1
    project.write("wiki/payment.md", examples[0])
    for path in ("src/payment/webhook.ts", "src/payment/refund.ts"):
        project.write(path, "x\n")
    assert project.run("checked", "payment").returncode == 0
    assert project.run("check").stdout == "ok: 1 page\n"


def test_every_field_of_the_report_is_explained(tmp_path):
    report = json.loads(subprocess.run([sys.executable, str(SKILL_DIR / "scripts/setup.py"), str(tmp_path)], capture_output=True, text=True).stdout)
    rows = dict(re.findall(r"^ *\| (`.*?`) \| (.*) \|$", text("references/start.md"), re.M))
    assert set(re.findall(r"`(\w+)`", " ".join(rows))) == set(report)
    assert {"`by`", "`add`", "`to`"} <= set(re.findall(r"`\w+`", rows["`hidden_from_claude`"]))


def test_the_user_is_offered_a_rule_on_how_code_is_written():
    """In the words that were tried, when a wiki starts and when an older one is brought up to date. It stands outside the block: there
    a project can change it, and no later run of setup.py brings it back."""
    rule = "Write code that is short, easy to read, and says what it means."
    sort, show = re.search(r"^## 2\. Sort\n(.*?)^## 3\. [^\n]*\n(.*?)^## 4\. ", text("references/start.md"), re.S | re.M).groups()
    assert f"`{rule}`" in sort
    assert f"- {rule}\n" in re.search(r"^AGENTS\.md, for every task\n((?:- .*\n)+)", show, re.M).group(1)
    update = re.search(r"^## Update: [^\n]*\n(.*?)^## ", text("SKILL.md"), re.S | re.M).group(1)
    assert re.search(rf"^\d\. .*outside the block.*`{re.escape(rule)}`", update, re.M)
    assert rule not in text("template/agents-block.md")


@pytest.fixture
def message() -> str:
    """What the skill tells the main agent to send to a worker."""
    return re.search(r"^```text\n(.*?)^```$", text("SKILL.md"), re.S | re.M).group(1)


def test_the_message_for_a_worker_holds_what_the_script_printed(project, message):
    for path in ("src/payment/webhook.ts", "src/payment/refund.ts"):
        project.write(path, "x\n")
    project.write("wiki/payment.md", re.search(r"^```markdown\n(---\n.*?)^```$", text("references/pages.md"), re.S | re.M).group(1))
    project.run("checked", "payment")
    project.write("src/payment/webhook.ts", "y\n")
    asked = re.search(r'wiki\.py for ("[^"<]+" [^`<]+)`', text("SKILL.md")).group(1)
    assert project.run("for", *shlex.split(asked)).stdout in message


def test_the_message_for_a_worker_keeps_it_out_of_the_wiki_and_asks_for_its_finds(message):
    """In the words of the block, which says the same to a worker that reads AGENTS.md."""
    assert message.startswith("You work for another agent.") and "Change nothing in wiki/" in message and "`wiki.py checked`" in message
    assert "`Wiki:`" in message and "`Skill problem:`" in message
