from contract_lib import CONTRACT_PATH, SKILLS_ROOT, check_all, check_record
from conftest import CONTRACT_TEXT

GOOD = {"contract": "1.0.0", "sections": ["Layout"], "skills": []}


def problems(tree, category="meta", name="a"):
    return check_record(tree.path / category / name / "reviewed-against.json", tree.path, CONTRACT_TEXT)


def test_a_matching_record_has_no_problems(skills_tree):
    skills_tree.skill("meta", "a")
    skills_tree.record("meta", "a", GOOD)
    assert problems(skills_tree) == []


def test_old_contract_version_is_reported(skills_tree):
    skills_tree.skill("meta", "a")
    skills_tree.record("meta", "a", {**GOOD, "contract": "0.9.0"})
    [message] = problems(skills_tree)
    assert "0.9.0" in message and "1.0.0" in message
    assert "review the skill" in message and "reviewed-against.json" in message


def test_missing_section_is_reported(skills_tree):
    skills_tree.skill("meta", "a")
    skills_tree.record("meta", "a", {**GOOD, "sections": ["Layout", "Gone"]})
    [message] = problems(skills_tree)
    assert "Gone" in message


def test_link_to_a_heading_that_exists_passes_and_one_that_vanished_fails(skills_tree):
    link = {"skill": "c", "heading": "Work split"}
    skills_tree.skill("meta", "b")
    skills_tree.record("meta", "b", {"skills": [link]})
    skills_tree.skill("teaching", "c", "# c\n\n## Work split\ntext\n")
    assert problems(skills_tree, "meta", "b") == []
    skills_tree.skill("teaching", "c", "# c\n\n## Other\n")
    [message] = problems(skills_tree, "meta", "b")
    assert "c" in message and "Work split" in message


def test_heading_inside_a_code_fence_does_not_count(skills_tree):
    skills_tree.skill("meta", "b")
    skills_tree.record("meta", "b", {"skills": [{"skill": "c", "heading": "Fake"}]})
    skills_tree.skill("teaching", "c", "# c\n```\n## Fake\n```\n")
    assert len(problems(skills_tree, "meta", "b")) == 1


def test_link_to_a_file_heading(skills_tree):
    link = {"skill": "c", "file": "references/x.md", "heading": "Steps"}
    skills_tree.skill("meta", "b")
    skills_tree.record("meta", "b", {"skills": [link]})
    skills_tree.skill("teaching", "c", **{"references__x.md": "# x\n"})
    [message] = problems(skills_tree, "meta", "b")
    assert "Steps" in message
    skills_tree.skill("teaching", "c", **{"references__x.md": "# x\n\n## Steps\n"})
    assert problems(skills_tree, "meta", "b") == []
    skills_tree.record("meta", "b", {"skills": [{"skill": "c", "file": "references/missing.md"}]})
    [message] = problems(skills_tree, "meta", "b")
    assert "missing.md" in message


def test_link_to_an_unknown_skill_is_reported(skills_tree):
    skills_tree.skill("meta", "b")
    skills_tree.record("meta", "b", {"skills": [{"skill": "nobody", "heading": "X"}]})
    [message] = problems(skills_tree, "meta", "b")
    assert "nobody" in message


def test_same_skill_name_in_two_categories_is_ambiguous(skills_tree):
    skills_tree.skill("meta", "b")
    skills_tree.skill("meta", "c")
    skills_tree.skill("teaching", "c")
    skills_tree.record("meta", "b", {"skills": [{"skill": "c", "heading": "X"}]})
    [message] = problems(skills_tree, "meta", "b")
    assert "meta/c" in message and "teaching/c" in message


def test_malformed_record_names_the_file(skills_tree):
    skills_tree.skill("meta", "a")
    skills_tree.record("meta", "a", "{")
    [message] = problems(skills_tree)
    assert "meta/a/reviewed-against.json" in message and "Traceback" not in message


def test_unknown_key_and_wrong_type_are_reported(skills_tree):
    skills_tree.skill("meta", "a")
    skills_tree.record("meta", "a", {**GOOD, "extra": 1})
    [message] = problems(skills_tree)
    assert "extra" in message
    skills_tree.record("meta", "a", {**GOOD, "sections": "Layout"})
    [message] = problems(skills_tree)
    assert "sections" in message


def test_a_record_without_contract_key_may_still_link_skills(skills_tree):
    skills_tree.skill("meta", "b")
    skills_tree.skill("teaching", "c", "# c\n## Work split\n")
    skills_tree.record("meta", "b", {"skills": [{"skill": "c", "heading": "Work split"}]})
    assert problems(skills_tree, "meta", "b") == []


def test_check_all_collects_every_record_and_prefixes_the_path(skills_tree, tmp_contract):
    skills_tree.skill("meta", "a")
    skills_tree.skill("meta", "b")
    skills_tree.record("meta", "a", {**GOOD, "contract": "0.9.0"})
    skills_tree.record("meta", "b", {**GOOD, "contract": "0.8.0"})
    found = check_all(skills_tree.path, tmp_contract)
    assert len(found) == 2
    assert found[0].startswith("meta/a/reviewed-against.json: ")
    assert found[1].startswith("meta/b/reviewed-against.json: ")


def test_the_real_repo_records_are_current():
    found = check_all(SKILLS_ROOT, CONTRACT_PATH)
    assert found == [], "review the skill, then update its reviewed-against.json"


def test_heading_inside_a_tilde_fence_does_not_count_as_a_link_target(skills_tree):
    skills_tree.skill("meta", "b")
    skills_tree.record("meta", "b", {"skills": [{"skill": "c", "heading": "Fake"}]})
    skills_tree.skill("teaching", "c", "# c\n~~~\n## Fake\n~~~\n")
    assert len(problems(skills_tree, "meta", "b")) == 1


def test_a_contract_that_cannot_be_parsed_is_a_problem_not_a_traceback(skills_tree):
    skills_tree.skill("meta", "a")
    path = skills_tree.record("meta", "a", GOOD)
    [message] = check_record(path, skills_tree.path, "no version line here\n")
    assert "Contract version" in message


def test_a_record_that_is_not_utf8_names_the_file(skills_tree):
    skills_tree.skill("meta", "a")
    path = skills_tree.record("meta", "a", GOOD)
    path.write_bytes(b"\xff\xfe{}")
    [message] = problems(skills_tree)
    assert "reviewed-against.json" in message
