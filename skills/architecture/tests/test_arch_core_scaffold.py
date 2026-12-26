import json

import pytest

import record_template_versions
import scaffold
from scaffold import ScaffoldError

CONTRACT_1 = "# Contract\n\nContract version: 1.2.0\n\n## Layout\nold\n"
CONTRACT_2 = "# Contract\n\nContract version: 2.0.0\n\n## Layout\nnew\n"


@pytest.fixture
def template(tmp_path):
    root = tmp_path / "skill" / "template"
    files = {"contract.md": CONTRACT_1, "package.json": '{"name": "x"}\n', "src/a.ts": "export const a = 1;\n",
             "node_modules/skip/index.js": "x\n", ".DS_Store": "x\n"}
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    return root


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    return root


@pytest.fixture
def no_install(monkeypatch):
    calls = []
    monkeypatch.setattr(scaffold, "_run_install", lambda root: calls.append(root))
    return calls


def set_file(template, rel, text):
    (template / rel).write_text(text, encoding="utf-8")


def test_creates_the_files_and_puts_the_contract_in_docs(template, project, no_install):
    report = scaffold.scaffold(project, template)
    assert sorted(report["created"]) == ["docs/architecture/contract.md", "package.json", "src/a.ts"]
    assert (project / "docs/architecture/contract.md").read_text(encoding="utf-8") == CONTRACT_1
    assert not (project / "node_modules").exists() and not (project / ".DS_Store").exists()


def test_a_second_run_changes_nothing(template, project, no_install):
    scaffold.scaffold(project, template)
    report = scaffold.scaffold(project, template)
    assert report["created"] == [] and report["updated"] == [] and report["kept"] == []
    assert len(report["unchanged"]) == 3


def test_a_file_the_project_changed_is_kept(template, project, no_install):
    scaffold.scaffold(project, template)
    (project / "src/a.ts").write_text("export const a = 2;\n", encoding="utf-8")
    set_file(template, "src/a.ts", "export const a = 3;\n")
    report = scaffold.scaffold(project, template)
    assert report["kept"] == ["src/a.ts"]
    assert (project / "src/a.ts").read_text(encoding="utf-8") == "export const a = 2;\n"


def test_an_unchanged_older_recorded_version_is_updated(template, project, no_install):
    scaffold.scaffold(project, template)
    record_template_versions.record(template)
    set_file(template, "src/a.ts", "export const a = 3;\n")
    record_template_versions.record(template)
    report = scaffold.scaffold(project, template)
    assert report["updated"] == ["src/a.ts"]
    assert (project / "src/a.ts").read_text(encoding="utf-8") == "export const a = 3;\n"


def test_an_unrecorded_older_version_is_kept(template, project, no_install):
    scaffold.scaffold(project, template)
    set_file(template, "src/a.ts", "export const a = 3;\n")
    assert scaffold.scaffold(project, template)["kept"] == ["src/a.ts"]


def test_an_older_major_contract_stops_before_touching_anything(template, project, no_install):
    scaffold.scaffold(project, template)
    set_file(template, "contract.md", CONTRACT_2)
    set_file(template, "src/a.ts", "export const a = 9;\n")
    with pytest.raises(ScaffoldError, match="--upgrade-major"):
        scaffold.scaffold(project, template)
    assert "old" in (project / "docs/architecture/contract.md").read_text(encoding="utf-8")
    assert (project / "src/a.ts").read_text(encoding="utf-8") == "export const a = 1;\n"


def test_upgrade_major_lets_the_update_through(template, project, no_install):
    scaffold.scaffold(project, template)
    record_template_versions.record(template)
    set_file(template, "contract.md", CONTRACT_2)
    record_template_versions.record(template)
    report = scaffold.scaffold(project, template, upgrade_major=True)
    assert report["updated"] == ["docs/architecture/contract.md"]


def test_a_project_ahead_of_the_skill_is_an_error_even_with_the_flag(template, project, no_install):
    scaffold.scaffold(project, template)
    (project / "docs/architecture/contract.md").write_text(CONTRACT_2, encoding="utf-8")
    with pytest.raises(ScaffoldError, match="update the skill"):
        scaffold.scaffold(project, template, upgrade_major=True)


def test_another_document_in_the_contracts_place_is_never_overwritten(template, project, stack_skill, no_install):
    lease = project / "docs/architecture/contract.md"
    lease.parent.mkdir(parents=True)
    lease.write_text("# Contract with the builder\n", encoding="utf-8")
    with pytest.raises(ScaffoldError, match="move it or rename it"):
        scaffold.scaffold(project, template, upgrade_major=True)
    with pytest.raises(ScaffoldError, match="move it or rename it"):
        scaffold.scaffold_stack(project, stack_skill)
    assert lease.read_text(encoding="utf-8") == "# Contract with the builder\n"
    assert not (project / "package.json").exists()


def test_install_runs_only_when_package_files_changed(template, project, monkeypatch):
    calls = []
    monkeypatch.setattr(scaffold, "_run_install", lambda root: (calls.append(root), (root / "node_modules").mkdir()))
    assert scaffold.scaffold(project, template)["installed"] is True
    assert calls == [project]
    assert scaffold.scaffold(project, template)["installed"] is False
    assert scaffold.scaffold(project, template, skip_install=True)["installed"] is False
    assert calls == [project]


def test_missing_pnpm_is_a_clear_error(template, project, monkeypatch):
    monkeypatch.setattr(scaffold.shutil, "which", lambda name: None)
    with pytest.raises(ScaffoldError, match="pnpm"):
        scaffold.scaffold(project, template)


def test_record_is_idempotent_and_keeps_old_versions(template):
    assert sorted(record_template_versions.record(template)) == ["contract.md", "package.json", "src/a.ts"]
    assert record_template_versions.record(template) == []
    set_file(template, "src/a.ts", "export const a = 5;\n")
    assert record_template_versions.record(template) == ["src/a.ts"]
    versions = json.loads((template.parent / "template-versions.json").read_text(encoding="utf-8"))
    assert len(versions["src/a.ts"]) == 2


def test_every_shipped_template_file_version_is_recorded():
    versions = scaffold.load_versions(scaffold.TEMPLATE_DIR)
    missing = [rel for rel, text in scaffold.template_files(scaffold.TEMPLATE_DIR).items()
               if scaffold.text_hash(text) not in versions.get(rel, [])]
    assert missing == [], "run python3 skills/architecture/arch-core/scripts/record_template_versions.py, then commit template-versions.json"


def test_a_rerun_installs_when_node_modules_is_missing(template, project, monkeypatch):
    calls = []
    monkeypatch.setattr(scaffold, "_run_install", lambda root: calls.append(root))
    scaffold.scaffold(project, template)
    assert scaffold.scaffold(project, template)["installed"] is True
    (project / "node_modules").mkdir()
    assert scaffold.scaffold(project, template)["installed"] is False


def test_a_blocked_path_is_a_clear_error(template, project, no_install):
    (project / "src").write_text("a file where a folder must go\n", encoding="utf-8")
    with pytest.raises(ScaffoldError, match="src"):
        scaffold.scaffold(project, template)


def test_a_version_line_with_trailing_text_still_gates(template, project, no_install):
    scaffold.scaffold(project, template)
    (project / "docs/architecture/contract.md").write_text(CONTRACT_1.replace("1.2.0", "1.2.0 (notes)"), encoding="utf-8")
    set_file(template, "contract.md", CONTRACT_2)
    with pytest.raises(ScaffoldError, match="--upgrade-major"):
        scaffold.scaffold(project, template)


def test_the_contract_is_always_replaced_so_the_gate_closes_after_an_upgrade(template, project, no_install):
    scaffold.scaffold(project, template)
    (project / "docs/architecture/contract.md").write_text(CONTRACT_1 + "my note\n", encoding="utf-8")
    set_file(template, "contract.md", CONTRACT_2)
    scaffold.scaffold(project, template, upgrade_major=True)
    assert (project / "docs/architecture/contract.md").read_text(encoding="utf-8") == CONTRACT_2
    assert scaffold.scaffold(project, template)["kept"] == []


@pytest.fixture
def stack_skill(tmp_path):
    """A made-up stack skill, written for contract MAJOR 1 like the project in these tests."""
    root = tmp_path / "skills" / "arch-web"
    (root / "template/architecture/stacks").mkdir(parents=True)
    (root / "template/architecture/stacks/web.json").write_text("{}\n", encoding="utf-8")
    (root / "reviewed-against.json").write_text('{"contract": "1.0.0", "sections": [], "skills": []}', encoding="utf-8")
    return root


def test_a_stack_adds_its_own_files_and_nothing_else(template, project, stack_skill, no_install):
    scaffold.scaffold(project, template)
    before = {path: path.read_text(encoding="utf-8") for path in project.rglob("*") if path.is_file()}
    assert scaffold.scaffold_stack(project, stack_skill)["created"] == ["architecture/stacks/web.json"]
    assert scaffold.scaffold_stack(project, stack_skill)["unchanged"] == ["architecture/stacks/web.json"]
    assert {path: path.read_text(encoding="utf-8") for path in before} == before


@pytest.mark.parametrize(("reviewed", "advice"), [("0.1.0", "update the skill arch-web"), ("1.3.0", "without --from first"), ("2.0.0", "without --from first")])
def test_a_stack_written_for_another_contract_stops_before_touching_anything(template, project, stack_skill, no_install, reviewed, advice):
    scaffold.scaffold(project, template)
    (stack_skill / "reviewed-against.json").write_text(json.dumps({"contract": reviewed}), encoding="utf-8")
    with pytest.raises(ScaffoldError, match=f"contract is 1.2.0 but arch-web was written for {reviewed}: .*{advice}"):
        scaffold.scaffold_stack(project, stack_skill)
    assert not (project / "architecture").exists()


def test_a_stack_needs_a_project_that_has_the_contract(project, stack_skill, no_install):
    with pytest.raises(ScaffoldError, match="without --from first"):
        scaffold.scaffold_stack(project, stack_skill)


def test_a_skill_is_found_by_name_beside_arch_core_or_by_path(stack_skill):
    assert scaffold.find_skill("arch-core") == scaffold.TEMPLATE_DIR.parent
    assert scaffold.find_skill(str(stack_skill)) == stack_skill
    with pytest.raises(ScaffoldError, match="install the skill"):
        scaffold.find_skill("arch-nothing")
    (stack_skill / "reviewed-against.json").unlink()
    with pytest.raises(ScaffoldError, match="reviewed-against.json"):
        scaffold.find_skill(str(stack_skill))


def test_files_the_template_no_longer_has_are_listed_and_left_alone(template, project, no_install):
    record_template_versions.record(template)
    scaffold.scaffold(project, template)
    (template / "src/a.ts").unlink()
    report = scaffold.scaffold(project, template)
    assert report["retired"] == ["src/a.ts"]
    assert (project / "src/a.ts").is_file()


def test_a_project_with_its_own_package_file_is_told_what_it_lacks(template, project, no_install):
    wanted = {"type": "module", "scripts": {"check": "a && b", "lint": "eslint src"}, "devDependencies": {"eslint": "^10.0.0", "vitest": "^5.0.0"}}
    set_file(template, "package.json", json.dumps(wanted))
    (project / "package.json").write_text(json.dumps({"scripts": {"check": "a"}, "dependencies": {"vitest": "^4.0.0"}}), encoding="utf-8")
    report = scaffold.scaffold(project, template)
    assert report["kept"] == ["package.json"]
    assert report["package_json_lacks"] == ["type", "scripts.lint", "devDependencies.eslint"]
    assert report["package_json_differs"] == ["scripts.check"]


def test_from_and_upgrade_major_do_not_go_together(project, capsys):
    with pytest.raises(SystemExit):
        scaffold.main(["scaffold.py", str(project), "--from", "arch-web", "--upgrade-major"])
    assert "run it without --from" in capsys.readouterr().err


def test_the_recorder_takes_a_stack_skill(stack_skill):
    assert record_template_versions.main(["record_template_versions.py", str(stack_skill)]) == 0
    assert list(json.loads((stack_skill / "template-versions.json").read_text(encoding="utf-8"))) == ["architecture/stacks/web.json"]


def test_a_broken_package_file_is_a_clear_error(template, project, no_install):
    (project / "package.json").write_text('{"scripts": ', encoding="utf-8")
    with pytest.raises(ScaffoldError, match="package.json is not valid JSON"):
        scaffold.scaffold(project, template)
