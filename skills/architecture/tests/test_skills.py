import re

import pytest

import scaffold
from conftest import ARCH_DIR
from contract_lib import CONTRACT_PATH, check_record

SKILL_FILES = sorted(ARCH_DIR.glob("*/SKILL.md"))
WORDS_OF_THE_CORE = ARCH_DIR.parent / "coding/readable-code/references/architecture.md"


def test_the_architecture_family_has_skills():
    assert SKILL_FILES


@pytest.mark.parametrize("skill_md", SKILL_FILES, ids=lambda p: p.parent.name)
def test_skill_files_follow_the_rules(skill_md):
    text = skill_md.read_text(encoding="utf-8")
    name = re.search(r"^name: (.+)$", text, re.MULTILINE).group(1)
    assert name == skill_md.parent.name
    assert len(name) <= 64
    description = re.search(r"^description: (.+)$", text, re.MULTILINE).group(1)
    assert description.startswith("Use when") and len(description) <= 1024
    assert len(text.splitlines()) < 500
    assert "## Reporting problems with this skill" in text


@pytest.mark.parametrize("skill", [path.parent for path in SKILL_FILES] + [WORDS_OF_THE_CORE.parents[1]], ids=lambda p: p.name)
def test_each_skill_records_what_it_relies_on(skill):
    record = skill / "reviewed-against.json"
    assert record.is_file()
    assert check_record(record, ARCH_DIR.parent, CONTRACT_PATH.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("page", [ARCH_DIR / "arch-core/SKILL.md", WORDS_OF_THE_CORE], ids=lambda p: p.name)
def test_every_template_file_a_skill_names_exists(page):
    text = page.read_text(encoding="utf-8")
    named = re.findall(r"`((?:src|scripts|architecture|docs)/[\w./-]+\.\w+)`", text)
    written = {scaffold.DESTINATIONS.get(rel, rel) for rel in scaffold.template_files(scaffold.TEMPLATE_DIR)}
    assert named and [path for path in named if path not in written] == []


@pytest.mark.parametrize("skill_md", SKILL_FILES, ids=lambda p: p.parent.name)
def test_a_skill_and_its_references_name_each_other(skill_md):
    named = set(re.findall(r"`(references/[\w./-]+\.md)`", skill_md.read_text(encoding="utf-8")))
    ours = {str(path.relative_to(skill_md.parent)) for path in skill_md.parent.glob("references/*.md")}
    assert ours <= named


def section(skill, heading):
    text = (ARCH_DIR / skill / "SKILL.md").read_text(encoding="utf-8")
    return text.partition(f"\n## {heading}\n")[2].partition("\n## ")[0]


def test_the_skill_explains_every_key_of_the_report(tmp_path):
    report = scaffold.scaffold(tmp_path, skip_install=True)
    first_cells = re.findall(r"^\| (`.+?) \|", (ARCH_DIR / "arch-core/references/update-a-project.md").read_text(encoding="utf-8"), re.MULTILINE)
    assert set(re.findall(r"`(\w+)`", " ".join(first_cells))) == set(report)
