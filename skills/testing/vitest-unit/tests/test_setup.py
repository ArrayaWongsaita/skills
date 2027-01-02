import json
import re
import subprocess
import sys

import pytest

from conftest import SKILL_DIR

FILES = ["AGENTS.md", "package.json", "scripts/unit-changed.mjs", "scripts/unit-faults.mjs", "scripts/unit-files.mjs"]
OURS = {"unit:changed": "node scripts/unit-changed.mjs", "unit:faults": "node scripts/unit-faults.mjs"}


@pytest.fixture
def bare(tmp_path):
    """A project that has tests and nothing of this skill."""
    root = tmp_path / "bare"
    root.mkdir()
    (root / "package.json").write_text('{\n    "name": "ร้าน",\n    "files": ["a", "b"],\n    "scripts": {\n        "dev": "next dev"\n    }\n}\n', encoding="utf-8")
    (root / "pnpm-lock.yaml").write_text("")
    return root


def set_up(root, *args):
    return subprocess.run([sys.executable, str(SKILL_DIR / "scripts/setup.py"), str(root), *args], capture_output=True, text=True, encoding="utf-8")


def files(root):
    return {str(path.relative_to(root)): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def test_a_first_run_puts_everything_in(bare):
    report = json.loads(set_up(bare).stdout)
    assert sorted(report["created"] + report["updated"]) == FILES and report["kept"] == []
    assert json.loads((bare / "package.json").read_text())["scripts"] == {"dev": "next dev", **OURS}
    for name in FILES[2:]:
        assert (bare / name).read_bytes() == (SKILL_DIR / "template" / name.split("/")[1]).read_bytes()


def test_a_second_run_changes_nothing(bare):
    set_up(bare)
    before = files(bare)
    report = json.loads(set_up(bare).stdout)
    assert report["unchanged"] == FILES and report["created"] == report["updated"] == []
    assert files(bare) == before


def test_package_json_keeps_its_form(bare):
    before = (bare / "package.json").read_text(encoding="utf-8")
    set_up(bare)
    after = (bare / "package.json").read_text(encoding="utf-8")
    assert [line for line in after.splitlines() if "unit:" not in line] == before.splitlines()
    assert after.endswith("}\n") and '        "unit:changed": "node scripts/unit-changed.mjs",\n' in after


@pytest.mark.parametrize("text", ['{"name": "a"}', '{"scripts": {}}', '{"x": {"scripts": {"a": "b"}}, "scripts": {"c": "d"}}', "{}"])
def test_other_forms_of_package_json(bare, text):
    (bare / "package.json").write_text(text)
    assert set_up(bare).returncode == 0
    after = json.loads((bare / "package.json").read_text())
    assert after == {**json.loads(text), "scripts": {**json.loads(text).get("scripts", {}), **OURS}}


def test_what_the_project_has_is_kept(bare):
    (bare / "package.json").write_text('{"scripts": {"unit:changed": "own"}}')
    (bare / "scripts").mkdir()
    (bare / "scripts/build.mjs").write_text("own")
    (bare / "AGENTS.md").write_bytes(b"# Rules\r\n\r\nNo tabs.")
    assert json.loads(set_up(bare).stdout)["kept"] == ["unit:changed"]
    assert json.loads((bare / "package.json").read_text())["scripts"]["unit:changed"] == "own"
    assert (bare / "scripts/build.mjs").read_text() == "own"
    assert (bare / "AGENTS.md").read_bytes().startswith(b"# Rules\r\n\r\nNo tabs.\r\n\r\n<!-- BEGIN:vitest-unit")


def test_an_older_block_is_replaced_in_its_place(bare):
    (bare / "AGENTS.md").write_text("before\n\n<!-- BEGIN:vitest-unit old -->\nold\n<!-- END:vitest-unit -->\n\nafter\n")
    set_up(bare)
    text = (bare / "AGENTS.md").read_text()
    assert text.startswith("before\n\n<!-- BEGIN") and text.endswith("-->\n\nafter\n") and "\nold\n" not in text


@pytest.mark.parametrize("lock, name, command", [("pnpm-lock.yaml", "pnpm unit:changed", "pnpm unit:changed --since"),
                                                 ("package-lock.json", "npm run unit:changed", "npm run unit:changed -- --since"),
                                                 ("yarn.lock", "yarn unit:changed", "yarn unit:changed --since"),
                                                 ("bun.lock", "bun run unit:changed", "bun run unit:changed --since")])
def test_the_block_uses_the_package_manager_of_the_project(bare, lock, name, command):
    (bare / "pnpm-lock.yaml").unlink()
    (bare / lock).write_text("")
    set_up(bare)
    text = (bare / "AGENTS.md").read_text()
    assert f"`{name}`" in text and command in text and "{" not in text
    assert len(re.sub(r"<!--.*?-->", "", text).split()) < 120


def test_another_folder_for_the_scripts(bare):
    set_up(bare, "--scripts", "tools/unit")
    assert (bare / "tools/unit/unit-files.mjs").is_file() and not (bare / "scripts").exists()
    assert json.loads((bare / "package.json").read_text())["scripts"]["unit:faults"] == "node tools/unit/unit-faults.mjs"


def test_a_project_with_an_architecture_contract_is_left_alone(bare):
    (bare / "docs/architecture").mkdir(parents=True)
    (bare / "docs/architecture/contract.md").write_text("# Contract\n\nContract version: 2.1.0\n")
    before = files(bare)
    result = set_up(bare)
    assert result.returncode == 1 and "pnpm faults" in result.stderr and files(bare) == before


@pytest.mark.parametrize("spoil", [
    lambda root: (root / "package.json").unlink(), lambda root: (root / "package.json").write_text("{"),
    lambda root: (root / "package.json").write_text('{"scripts": []}'), lambda root: (root / "scripts").symlink_to("/tmp"),
    lambda root: (root / "AGENTS.md").write_text("<!-- BEGIN:vitest-unit -->\n")])
def test_what_it_refuses_leaves_no_trace(bare, spoil):
    spoil(bare)
    before = files(bare)
    result = set_up(bare)
    assert result.returncode == 1 and result.stderr and "Traceback" not in result.stderr
    assert files(bare) == before


def test_it_names_what_hides_the_block_from_claude(bare):
    (bare / "CLAUDE.md").write_text("Rules\n")
    assert json.loads(set_up(bare).stdout)["hidden_from_claude"] == {"by": "CLAUDE.md", "add": "@AGENTS.md", "to": "CLAUDE.md"}
    (bare / "CLAUDE.md").write_text("@AGENTS.md\n")
    assert json.loads(set_up(bare).stdout)["hidden_from_claude"] is None


def test_the_installed_scripts_run(project):
    assert set_up(project.root, "--scripts", "tools").returncode == 0
    project.commit()
    project.add("src/rates.ts")
    for name in ("changed", "faults"):
        result = subprocess.run(["node", f"tools/unit-{name}.mjs"], cwd=project.root, capture_output=True, text=True, encoding="utf-8")
        assert result.returncode == 0, result.stdout + result.stderr


def test_the_lock_file_of_a_workspace_counts(tmp_path, bare):
    (tmp_path / ".git").mkdir()
    (bare / "pnpm-lock.yaml").rename(tmp_path / "yarn.lock")
    set_up(bare)
    assert "`yarn unit:changed`" in (bare / "AGENTS.md").read_text()
