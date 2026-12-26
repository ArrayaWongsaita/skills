import json
import re
import subprocess
import sys

import pytest

from conftest import SKILL_DIR

REFERENCES = {"references/start.md", "references/writing.md"}


def text(name: str) -> str:
    return (SKILL_DIR / name).read_text(encoding="utf-8")


@pytest.fixture
def everything() -> str:
    return "\n".join(text(name) for name in ("SKILL.md", *sorted(REFERENCES), "template/agents-block.md"))


def test_the_frontmatter_names_the_folder_and_says_when_to_use_it():
    fields = dict(line.split(": ", 1) for line in re.match(r"---\n(.*?)\n---\n", text("SKILL.md"), re.S).group(1).split("\n"))
    assert fields["name"] == SKILL_DIR.name == "playwright-e2e"
    assert fields["description"].startswith("Use when") and len(fields["description"]) <= 1024


def test_the_skill_is_short():
    assert len(text("SKILL.md").split()) < 1200


def test_the_references_are_linked_and_there_are_no_others():
    assert set(re.findall(r"references/[\w-]+\.md", text("SKILL.md"))) == REFERENCES
    assert {f"references/{path.name}" for path in (SKILL_DIR / "references").iterdir()} == REFERENCES


def test_every_script_and_flag_in_the_texts_exists(everything):
    assert set(re.findall(r"<skill>/(scripts/[\w.]+)", everything)) == {"scripts/setup.py"}
    script = text("template/e2e-changed.mjs")
    flags = set(re.findall(r"e2e:changed(?: --)? (--[a-z-]+)", everything)) | {"--config"}
    assert flags >= {"--since", "--last-failed"} and all(f'"{flag}"' in script for flag in flags)
    assert "--tests" in everything and '"--tests"' in text("scripts/setup.py")


def test_the_example_map_works(project):
    example = json.loads(re.search(r"^```json\n(.*?)^```$", text("SKILL.md"), re.S | re.M).group(1))
    project.areas(**example)
    project.write("app/shop/cart/page.tsx")
    assert project.run().returncode == 0


def test_every_field_of_the_report_is_explained(project):
    report = json.loads(subprocess.run([sys.executable, str(SKILL_DIR / "scripts/setup.py"), str(project.root)], capture_output=True, text=True).stdout)
    rows = re.findall(r"^\| (`.*?`) \|", text("references/start.md"), re.M)
    assert set(re.findall(r"`(\w+)`", " ".join(rows))) == set(report)
