import pytest

import contract_lib
from contract_lib import (
    CONTRACT_PATH,
    VERSIONS_PATH,
    ContractError,
    check_versions,
    contract_sections,
    contract_version,
    load_versions,
    record,
    text_hash,
)


def test_version_is_read_from_the_version_line():
    assert contract_version("Contract version: 1.2.3\n") == "1.2.3"


@pytest.mark.parametrize("text", ["no version here\n", "Contract version: 1.0.0\nContract version: 1.0.1\n", "Contract version: 1.2\n"])
def test_missing_or_repeated_or_malformed_version_line_is_an_error(text):
    with pytest.raises(ContractError):
        contract_version(text)


def test_sections_are_level_two_headings():
    assert contract_sections("## A\ntext\n### B\n## C\n") == ["A", "C"]


def test_heading_inside_a_code_fence_is_not_a_section():
    text = "## Real\n```\n## Fake\n```\n## Other\n"
    assert contract_sections(text) == ["Real", "Other"]


def test_duplicate_section_is_an_error():
    with pytest.raises(ContractError):
        contract_sections("## A\n## A\n")


def test_crlf_does_not_change_the_hash():
    assert text_hash("a\nb\n") == text_hash("a\r\nb\r\n")
    assert text_hash("a\nb\n") != text_hash("a\nc\n")


def test_record_writes_version_hash_and_note(tmp_contract, tmp_path):
    versions = tmp_path / "versions.json"
    assert record(tmp_contract, versions, "first") == "1.0.0"
    assert load_versions(versions) == [
        {"version": "1.0.0", "hash": text_hash(tmp_contract.read_text(encoding="utf-8")), "note": "first"}
    ]


def test_recording_twice_is_a_no_op(tmp_contract, tmp_path):
    versions = tmp_path / "versions.json"
    record(tmp_contract, versions)
    assert record(tmp_contract, versions) is None
    assert len(load_versions(versions)) == 1


def test_edited_text_with_same_version_is_refused_and_check_names_the_fix(tmp_contract, tmp_path):
    versions = tmp_path / "versions.json"
    record(tmp_contract, versions)
    tmp_contract.write_text(tmp_contract.read_text(encoding="utf-8") + "more\n", encoding="utf-8")
    with pytest.raises(ContractError):
        record(tmp_contract, versions)
    problems = check_versions(tmp_contract, versions)
    assert len(problems) == 1
    assert "bump" in problems[0] and "record_contract_versions.py" in problems[0]


def test_new_version_is_recorded_after_the_old_one(tmp_contract, tmp_path):
    versions = tmp_path / "versions.json"
    record(tmp_contract, versions)
    text = tmp_contract.read_text(encoding="utf-8").replace("1.0.0", "1.1.0") + "more\n"
    tmp_contract.write_text(text, encoding="utf-8")
    assert record(tmp_contract, versions) == "1.1.0"
    assert [entry["version"] for entry in load_versions(versions)] == ["1.0.0", "1.1.0"]
    assert check_versions(tmp_contract, versions) == []


def test_lower_version_than_the_latest_is_refused(tmp_contract, tmp_path):
    versions = tmp_path / "versions.json"
    record(tmp_contract, versions)
    tmp_contract.write_text(tmp_contract.read_text(encoding="utf-8").replace("1.0.0", "1.1.0"), encoding="utf-8")
    record(tmp_contract, versions)
    tmp_contract.write_text(tmp_contract.read_text(encoding="utf-8").replace("1.1.0", "1.0.5"), encoding="utf-8")
    with pytest.raises(ContractError, match="lower"):
        record(tmp_contract, versions)


def test_unrecorded_contract_is_reported(tmp_contract, tmp_path):
    problems = check_versions(tmp_contract, tmp_path / "missing.json")
    assert len(problems) == 1 and "1.0.0" in problems[0]


def test_malformed_versions_json_names_the_file(tmp_path):
    bad = tmp_path / "bad-versions.json"
    bad.write_text("{", encoding="utf-8")
    with pytest.raises(ContractError, match="bad-versions.json"):
        load_versions(bad)


def test_the_shipped_contract_is_recorded():
    assert check_versions(CONTRACT_PATH, VERSIONS_PATH) == []


def test_heading_inside_a_tilde_fence_is_not_a_section():
    assert contract_sections("## A\n~~~\n## Fake\n~~~\n## B\n") == ["A", "B"]


def test_an_inner_triple_backtick_line_does_not_close_a_four_backtick_fence():
    text = "## A\n````\n```\n## Fake\n```\n````\n## B\n"
    assert contract_sections(text) == ["A", "B"]


def test_a_fence_may_be_indented_up_to_three_spaces():
    assert contract_sections("## A\n   ```\n## Fake\n   ```\n## B\n") == ["A", "B"]


def test_a_version_with_leading_zeros_is_not_a_version():
    with pytest.raises(ContractError):
        contract_version("Contract version: 01.0.0\n")


def test_versions_file_of_the_wrong_shape_is_an_error_naming_the_file(tmp_path):
    for body in ('{"versions": {"a": 1}}', '{"versions": [{"version": "1.0.0"}]}', '{"versions": ["x"]}'):
        path = tmp_path / "shape-versions.json"
        path.write_text(body, encoding="utf-8")
        with pytest.raises(ContractError, match="shape-versions.json"):
            load_versions(path)


def test_versions_file_that_is_not_utf8_is_an_error_naming_the_file(tmp_path):
    path = tmp_path / "binary-versions.json"
    path.write_bytes(b"\xff\xfe")
    with pytest.raises(ContractError, match="binary-versions.json"):
        load_versions(path)
