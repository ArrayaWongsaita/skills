import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import SKILL_DIR

ENV = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
REPORT = {"created": [], "updated": [], "unchanged": [], "excluded": [], "hidden_from_claude": None, "block_left_out": False}
OLD_BLOCK = "<!-- BEGIN:project-wiki (other words) -->\nold text\n<!-- END:project-wiki -->"


@pytest.fixture
def app(tmp_path) -> Path:
    folder = tmp_path / "app"
    folder.mkdir()
    return folder


def run(folder: Path, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    script = SKILL_DIR / "scripts" / "setup.py"
    return subprocess.run([sys.executable, str(script), str(folder), *args], capture_output=True, text=True, encoding="utf-8",
                          env={**ENV, **(env or {})})


def set_up(folder: Path, *args: str) -> dict:
    result = run(folder, *args)
    assert (result.returncode, result.stderr) == (0, "")
    return json.loads(result.stdout)


def git(folder: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(folder), "-c", "user.name=a", "-c", "user.email=a@example.com", *args],
                          check=True, capture_output=True, text=True, env=ENV).stdout


def snapshot(folder: Path) -> dict[str, bytes]:
    return {str(path.relative_to(folder)): path.read_bytes() for path in folder.rglob("*") if path.is_file() and ".git" not in path.parts}


def block(name: str = "wiki") -> str:
    return (SKILL_DIR / "template" / "agents-block.md").read_text(encoding="utf-8").strip().replace("{wiki}", name)


# A new project, and a second run


def test_an_empty_project_gets_the_block_and_the_script_and_a_second_run_changes_nothing(app):
    assert set_up(app) == {**REPORT, "created": ["AGENTS.md", "wiki/wiki.py"]}
    assert (app / "wiki/wiki.py").read_bytes() == (SKILL_DIR / "template" / "wiki.py").read_bytes()
    first = snapshot(app)
    assert set_up(app) == {**REPORT, "unchanged": ["AGENTS.md", "wiki/wiki.py"]}
    assert snapshot(app) == first


def test_the_commands_in_the_block_run_as_they_are_written(app):
    set_up(app, "--name", "agent-wiki")
    (app / "pay.ts").write_text("x\n")
    (app / "agent-wiki/payment.md").write_text("---\nsummary: Payments\ncovers: [pay.ts]\n---\n## Rules\n- x\n")
    commands = re.findall(r"`python3 ([^`]+)`", (app / "AGENTS.md").read_text(encoding="utf-8"))
    outputs = []
    for command in commands:
        words = shlex.split(command.replace("<files you will touch>", "pay.ts").replace("<page>", "payment"))
        outputs.append(subprocess.run([sys.executable, *words], cwd=app, capture_output=True, text=True, encoding="utf-8"))
    assert [(result.returncode, result.stderr) for result in outputs] == [(0, ""), (1, ""), (0, "")]
    assert "agent-wiki/payment.md  Payments" in outputs[0].stdout


def test_the_block_stays_under_200_words():
    assert len(block().split()) < 200


# The block in AGENTS.md


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_only_the_block_changes(app, newline):
    text = f"\ufeff# App  \n\nRules.\n{OLD_BLOCK}\nAfter it, without a last newline".replace("\n", newline)
    (app / "AGENTS.md").write_bytes(text.encode())
    assert set_up(app) == {**REPORT, "created": ["wiki/wiki.py"], "updated": ["AGENTS.md"]}
    assert (app / "AGENTS.md").read_bytes().decode() == text.replace(OLD_BLOCK.replace("\n", newline), block().replace("\n", newline))


@pytest.mark.parametrize("before, start", [("# App", "# App\n\n"), ("# App\n", "# App\n\n"), ("# App\n\n", "# App\n\n"), ("", ""),
                                           ("# App\r\n", "# App\r\n\r\n")])
def test_a_new_block_goes_after_one_blank_line(app, before, start):
    (app / "AGENTS.md").write_bytes(before.encode())
    set_up(app)
    newline = "\r\n" if "\r\n" in before else "\n"
    assert (app / "AGENTS.md").read_bytes().decode() == start + block().replace("\n", newline) + newline


@pytest.mark.parametrize("text", [
    "# App\n<!-- BEGIN:project-wiki (x) -->\nold\n", "# App\nold\n<!-- END:project-wiki -->\n", f"{OLD_BLOCK}\n{OLD_BLOCK}\n",
    "<!-- END:project-wiki -->\n<!-- BEGIN:project-wiki (x) -->\n",
])
def test_a_broken_block_is_refused(app, text):
    (app / "AGENTS.md").write_text(text)
    result = run(app)
    assert (result.stdout, result.returncode) == ("", 1)
    assert "AGENTS.md" in result.stderr and "Traceback" not in result.stderr
    assert snapshot(app) == {"AGENTS.md": text.encode()}


def test_an_agents_md_that_is_not_utf_8_is_refused(app):
    (app / "AGENTS.md").write_bytes(b"\xff\xfe#")
    result = run(app)
    assert (result.returncode, "Traceback" in result.stderr) == (1, False)
    assert snapshot(app) == {"AGENTS.md": b"\xff\xfe#"}


# The wiki's folder


def test_another_name_is_used_all_through_the_block_and_kept(app):
    assert set_up(app, "--name", "agent-wiki")["created"] == ["AGENTS.md", "agent-wiki/wiki.py"]
    text = (app / "AGENTS.md").read_text(encoding="utf-8")
    assert "python3 agent-wiki/wiki.py check" in text and not re.search(r"(?<!agent-)wiki/", text)
    assert set_up(app)["unchanged"] == ["AGENTS.md", "agent-wiki/wiki.py"]


def test_a_second_name_is_refused(app):
    set_up(app)
    before = snapshot(app)
    result = run(app, "--name", "agent-wiki")
    assert (result.returncode, "wiki/" in result.stderr) == (1, True)
    assert snapshot(app) == before


def test_of_two_wikis_one_has_to_be_named(app):
    set_up(app)
    (app / "wiki-copy").mkdir()
    (app / "wiki-copy/wiki.py").write_bytes((app / "wiki/wiki.py").read_bytes())
    assert run(app).returncode == 1
    assert set_up(app, "--name", "wiki")["unchanged"] == ["AGENTS.md", "wiki/wiki.py"]


@pytest.mark.parametrize("name", ["docs/wiki", "my wiki", "", "..", "-x"])
def test_a_name_that_is_not_one_plain_folder_is_wrong_use(app, name):
    result = run(app, f"--name={name}")
    assert (result.returncode, "usage: setup.py" in result.stderr) == (2, True)
    assert snapshot(app) == {}


def test_a_project_that_is_not_there_is_wrong_use(app):
    result = run(app / "none")
    assert (result.returncode, "usage: setup.py" in result.stderr) == (2, True)


@pytest.mark.parametrize("path", ["wiki/Home.md", "wiki/wiki.py", "wiki"])
def test_something_else_with_that_name_is_refused(app, path):
    (app / path).parent.mkdir(exist_ok=True)
    (app / path).write_text("not ours")
    result = run(app)
    assert (result.returncode, "--name" in result.stderr) == (1, True)
    assert snapshot(app) == {path: b"not ours"}


def test_an_empty_folder_is_used(app):
    (app / "wiki").mkdir()
    assert set_up(app)["created"] == ["AGENTS.md", "wiki/wiki.py"]


def test_an_older_script_of_ours_is_replaced_and_the_pages_stay(app):
    set_up(app)
    current = (app / "wiki/wiki.py").read_bytes()
    (app / "wiki/wiki.py").write_text('"""Written by the project-wiki skill. An older one."""\n')
    (app / "wiki/payment.md").write_text("mine")
    assert set_up(app) == {**REPORT, "updated": ["wiki/wiki.py"], "unchanged": ["AGENTS.md"]}
    assert ((app / "wiki/wiki.py").read_bytes(), (app / "wiki/payment.md").read_text()) == (current, "mine")


# Claude Code reads AGENTS.md only when no CLAUDE.md is in the way


@pytest.mark.parametrize("files, hidden", [
    ({}, None),
    ({"app/CLAUDE.md": "# App"}, "CLAUDE.md"),
    ({"app/.claude/CLAUDE.md": "x"}, ".claude/CLAUDE.md"),
    ({"app/CLAUDE.local.md": "x"}, "CLAUDE.local.md"),
    ({"CLAUDE.md": "x"}, "../CLAUDE.md"),
    ({"app/CLAUDE.md": "See `@AGENTS.md` and mail@AGENTS.md"}, "CLAUDE.md"),
    ({"app/CLAUDE.md": "@docs/AGENTS.md"}, "CLAUDE.md"),
    ({"app/CLAUDE.md": "@AGENTS.md\n"}, None),
    ({"app/CLAUDE.md": "# App\n\nSee @./AGENTS.md first", "CLAUDE.md": "x", "app/CLAUDE.local.md": "x"}, None),
    ({"app/.claude/CLAUDE.md": "@../AGENTS.md"}, None),
    ({"CLAUDE.md": "@app/AGENTS.md"}, None),
    ({".claude/CLAUDE.md": "the user's own"}, None),
])
def test_a_claude_md_that_hides_the_block_is_named(app, files, hidden):
    from setup import hidden_from_claude

    for path, text in files.items():
        (app.parent / path).parent.mkdir(exist_ok=True)
        (app.parent / path).write_text(text)
    assert hidden_from_claude(app, home=app.parent) == hidden


def test_a_claude_md_that_is_a_link_to_agents_md_does_not_hide_it(app):
    from setup import hidden_from_claude

    (app / "AGENTS.md").write_text("x")
    os.symlink("AGENTS.md", app / "CLAUDE.md")
    assert hidden_from_claude(app, home=app.parent) is None


def test_the_report_names_the_file_that_hides_the_block(app):
    (app / "CLAUDE.md").write_text("# App\n")
    assert set_up(app)["hidden_from_claude"] == "CLAUDE.md"
    assert (app / "CLAUDE.md").read_text() == "# App\n"


def test_a_tracked_agents_md_gets_the_block_and_nothing_is_kept_out_of_git(app):
    git(app, "init", "-q")
    (app / "AGENTS.md").write_text("# App\n")
    git(app, "add", "AGENTS.md")
    assert set_up(app) == {**REPORT, "created": ["wiki/wiki.py"], "updated": ["AGENTS.md"]}
    assert git(app, "status", "--short") == "AM AGENTS.md\n?? wiki/\n"


def test_a_computer_without_git_can_use_it(app, tmp_path):
    result = run(app, "--local", env={"PATH": str(tmp_path)})
    assert (result.returncode, result.stderr) == (0, "")
    assert json.loads(result.stdout) == {**REPORT, "created": ["AGENTS.md", "wiki/wiki.py"]}


# --local


def test_local_keeps_the_wiki_and_a_new_agents_md_out_of_git(app):
    git(app, "init", "-q")
    exclude = app / ".git/info/exclude"
    exclude.parent.mkdir(exist_ok=True)
    exclude.write_text("*.log")
    report = set_up(app, "--local")
    assert report == {**REPORT, "created": ["AGENTS.md", "wiki/wiki.py"], "excluded": ["/wiki/", "/AGENTS.md"]}
    assert git(app, "status", "--short") == ""
    assert exclude.read_text() == "*.log\n/wiki/\n/AGENTS.md\n"
    assert set_up(app, "--local")["excluded"] == ["/wiki/", "/AGENTS.md"]
    assert exclude.read_text() == "*.log\n/wiki/\n/AGENTS.md\n"


def test_local_leaves_a_tracked_agents_md_alone(app):
    git(app, "init", "-q")
    (app / "AGENTS.md").write_text("# App\n")
    git(app, "add", "AGENTS.md")
    git(app, "commit", "-qm", "x")
    expected = {**REPORT, "excluded": ["/wiki/"], "block_left_out": True}
    assert set_up(app, "--local", "--name", "wiki") == {**expected, "created": ["wiki/wiki.py"]}
    assert ((app / "AGENTS.md").read_text(), git(app, "status", "--short")) == ("# App\n", "")


def test_a_local_wiki_stays_local_when_it_is_brought_up_to_date(app):
    git(app, "init", "-q")
    (app / "AGENTS.md").write_text("# App\n")
    git(app, "add", "AGENTS.md")
    set_up(app, "--local", "--name", "agent-wiki")
    assert set_up(app) == {**REPORT, "unchanged": ["agent-wiki/wiki.py"], "excluded": ["/agent-wiki/"], "block_left_out": True}
    assert (app / "AGENTS.md").read_text() == "# App\n"


def test_local_names_the_folder_of_a_project_inside_a_repository(app):
    git(app.parent, "init", "-q")
    assert set_up(app, "--local")["excluded"] == ["/app/wiki/", "/app/AGENTS.md"]
    assert git(app.parent, "status", "--short") == ""


def test_local_works_in_a_worktree(app, tmp_path):
    git(app, "init", "-q")
    git(app, "commit", "-qm", "x", "--allow-empty")
    git(app, "worktree", "add", "-q", str(tmp_path / "other"))
    shutil.rmtree(app / ".git/info", ignore_errors=True)  # a repository made without git's templates has none
    assert set_up(tmp_path / "other", "--local")["excluded"] == ["/wiki/", "/AGENTS.md"]
    assert git(tmp_path / "other", "status", "--short") == ""


def test_local_without_git_writes_the_block(app):
    assert set_up(app, "--local") == {**REPORT, "created": ["AGENTS.md", "wiki/wiki.py"]}


def test_local_refuses_a_wiki_that_git_tracks(app):
    git(app, "init", "-q")
    set_up(app)
    git(app, "add", ".")
    before = snapshot(app)
    result = run(app, "--local")
    assert (result.returncode, "git" in result.stderr) == (1, True)
    assert snapshot(app) == before
    assert "/wiki/" not in ((app / ".git/info/exclude").read_text() if (app / ".git/info/exclude").exists() else "")
