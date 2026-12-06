import subprocess
import sys

import pytest

from conftest import CONTRACT_TEXT
from contract_lib import ContractError, dependents


@pytest.fixture
def tree(skills_tree):
    skills_tree.skill("meta", "a")
    skills_tree.skill("meta", "b")
    skills_tree.skill("teaching", "c", "# c\n## Work split\n")
    skills_tree.record("meta", "a", {"contract": "1.0.0", "sections": ["Layout"]})
    skills_tree.record("meta", "b", {"skills": [{"skill": "c", "heading": "Work split"}]})
    return skills_tree


def test_contract_target_lists_every_skill_with_a_contract_key(tree):
    assert [skill for skill, _ in dependents(tree.path, CONTRACT_TEXT, "contract")] == ["meta/a"]


def test_section_target_lists_only_skills_that_rely_on_it(tree):
    assert [skill for skill, _ in dependents(tree.path, CONTRACT_TEXT, "Layout")] == ["meta/a"]
    assert dependents(tree.path, CONTRACT_TEXT, "Rules") == []


def test_skill_target_lists_skills_that_link_it_with_the_heading(tree):
    [(skill, relies_on)] = dependents(tree.path, CONTRACT_TEXT, "c")
    assert skill == "meta/b" and "Work split" in relies_on


def test_no_dependents_gives_an_empty_list(tree):
    assert dependents(tree.path, CONTRACT_TEXT, "b") == []


def test_unknown_target_is_an_error(tree):
    with pytest.raises(ContractError, match="nonsense"):
        dependents(tree.path, CONTRACT_TEXT, "nonsense")


def run_impact(scripts_dir, *args):
    return subprocess.run([sys.executable, str(scripts_dir / "impact.py"), *args], capture_output=True, text=True)


def test_command_line_exit_codes(scripts_dir):
    ok = run_impact(scripts_dir, "contract")
    assert ok.returncode == 0 and ok.stderr == ""
    bad = run_impact(scripts_dir, "nonsense")
    assert bad.returncode == 2 and "nonsense" in bad.stderr
    assert run_impact(scripts_dir).returncode == 2
