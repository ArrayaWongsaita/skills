import json
import re
import subprocess
import sys

import pytest

from conftest import SKILL_DIR

FILES = ["AGENTS.md", "e2e/areas.json", "e2e/e2e-changed.mjs", "package.json"]


@pytest.fixture
def bare(tmp_path):
    """A project that has tests and nothing of this skill."""
    root = tmp_path / "bare"
    (root / "e2e").mkdir(parents=True)
    (root / "package.json").write_text('{\n    "name": "ร้าน",\n    "files": ["a", "b"],\n    "scripts": {\n        "dev": "next dev"\n    }\n}\n', encoding="utf-8")
    (root / "pnpm-lock.yaml").write_text("")
    (root / "playwright.config.ts").write_text("")
    return root


def set_up(root, *args):
    return subprocess.run([sys.executable, str(SKILL_DIR / "scripts/setup.py"), str(root), *args], capture_output=True, text=True, encoding="utf-8")


def files(root):
    return {str(path.relative_to(root)): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def test_a_first_run_puts_everything_in(bare):
    report = json.loads(set_up(bare).stdout)
    assert sorted(report["created"] + report["updated"]) == FILES and report["kept"] == []
    assert json.loads((bare / "package.json").read_text())["scripts"] == {
        "dev": "next dev", "e2e": "playwright test", "e2e:changed": "node e2e/e2e-changed.mjs"}
    areas = json.loads((bare / "e2e/areas.json").read_text())
    assert areas == {"areas": {"@main": ["package.json", "playwright.config.ts", "pnpm-lock.yaml"]}, "ignore": ["docs/**", "**/*.md"]}
    assert (bare / "e2e/e2e-changed.mjs").read_bytes() == (SKILL_DIR / "template/e2e-changed.mjs").read_bytes()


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
    assert [line for line in after.splitlines() if "e2e" not in line] == before.splitlines()
    assert after.endswith("}\n") and '        "e2e": "playwright test",\n' in after


@pytest.mark.parametrize("text", ['{"name": "a"}', '{"scripts": {}}', '{"x": {"scripts": {"a": "b"}}, "scripts": {"c": "d"}}', "{}"])
def test_other_forms_of_package_json(bare, text):
    (bare / "package.json").write_text(text)
    assert set_up(bare).returncode == 0
    after = json.loads((bare / "package.json").read_text())
    assert after["scripts"]["e2e"] == "playwright test"
    assert after == {**json.loads(text), "scripts": {**json.loads(text).get("scripts", {}), **{key: after["scripts"][key] for key in ("e2e", "e2e:changed")}}}


def test_what_the_project_has_is_kept(bare):
    (bare / "package.json").write_text('{"scripts": {"e2e": "next build && playwright test"}}')
    (bare / "e2e/areas.json").write_text('{"areas": {}}')
    (bare / "AGENTS.md").write_bytes(b"# Rules\r\n\r\nNo tabs.")
    report = json.loads(set_up(bare).stdout)
    assert report["kept"] == ["e2e"]
    assert json.loads((bare / "package.json").read_text())["scripts"]["e2e"] == "next build && playwright test"
    assert (bare / "e2e/areas.json").read_text() == '{"areas": {}}'
    assert (bare / "AGENTS.md").read_bytes().startswith(b"# Rules\r\n\r\nNo tabs.\r\n\r\n<!-- BEGIN:playwright-e2e")


def test_an_older_block_is_replaced_in_its_place(bare):
    (bare / "AGENTS.md").write_text("before\n\n<!-- BEGIN:playwright-e2e old -->\nold\n<!-- END:playwright-e2e -->\n\nafter\n")
    set_up(bare)
    text = (bare / "AGENTS.md").read_text()
    assert text.startswith("before\n\n<!-- BEGIN") and text.endswith("-->\n\nafter\n") and "\nold\n" not in text


@pytest.mark.parametrize("lock, name, command", [("pnpm-lock.yaml", "pnpm e2e:changed", "pnpm e2e:changed --since"),
                                                 ("package-lock.json", "npm run e2e:changed", "npm run e2e:changed -- --since"),
                                                 ("yarn.lock", "yarn e2e:changed", "yarn e2e:changed --since"),
                                                 ("bun.lock", "bun run e2e:changed", "bun run e2e:changed --since")])
def test_the_block_uses_the_package_manager_of_the_project(bare, lock, name, command):
    (bare / "pnpm-lock.yaml").unlink()
    (bare / lock).write_text("")
    set_up(bare)
    text = (bare / "AGENTS.md").read_text()
    assert f"`{name}`" in text and command in text and "{" not in text
    assert len(re.sub(r"<!--.*?-->", "", text).split()) < 120


def test_another_folder_for_the_tests(bare):
    (bare / "e2e").rename(bare / "tests")
    set_up(bare, "--tests", "tests")
    assert (bare / "tests/areas.json").is_file() and "tests/areas.json" in (bare / "AGENTS.md").read_text()
    assert json.loads((bare / "package.json").read_text())["scripts"]["e2e:changed"] == "node tests/e2e-changed.mjs"


@pytest.mark.parametrize("spoil", [
    lambda root: (root / "package.json").unlink(), lambda root: (root / "package.json").write_text("{"),
    lambda root: (root / "package.json").write_text('{"scripts": []}'), lambda root: (root / "e2e").rmdir(),
    lambda root: (root / "AGENTS.md").write_text("<!-- BEGIN:playwright-e2e -->\n")])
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


def test_the_installed_script_runs(project):
    (project.root / "e2e/e2e-changed.mjs").unlink()
    assert set_up(project.root).returncode == 0
    project.commit()
    project.write("app/cart/page.tsx")
    assert project.run().returncode == 0


def test_the_lock_file_of_a_workspace_counts(tmp_path, bare):
    (tmp_path / ".git").mkdir()
    (bare / "pnpm-lock.yaml").rename(tmp_path / "yarn.lock")
    set_up(bare)
    assert "`yarn e2e:changed`" in (bare / "AGENTS.md").read_text()
