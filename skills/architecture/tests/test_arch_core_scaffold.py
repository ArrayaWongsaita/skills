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
