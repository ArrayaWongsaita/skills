import hashlib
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
REPORT = {"created": [], "updated": [], "unchanged": [], "removed": [], "local": False, "excluded": [], "block_left_out": False, "hidden_from_claude": None}
LOCAL = {**REPORT, "local": True}
NEW = ["AGENTS.md", "wiki/.gitattributes", "wiki/wiki.py"]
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


def visible(folder: Path) -> str:
    """What git would take in with `git add -A`."""
    return git(folder, "status", "--short", "--untracked-files=all")


def snapshot(folder: Path) -> dict[str, bytes]:
    return {str(path.relative_to(folder)): path.read_bytes() for path in folder.rglob("*") if path.is_file() and ".git" not in path.parts}


def block(name: str = "wiki") -> str:
    return (SKILL_DIR / "template" / "agents-block.md").read_text(encoding="utf-8").strip().replace("{wiki}", name)


# A new project, and a second run


def test_an_empty_project_gets_the_block_and_the_script_and_a_second_run_changes_nothing(app):
    assert set_up(app) == {**REPORT, "created": NEW}
    assert (app / "wiki/wiki.py").read_bytes() == (SKILL_DIR / "template" / "wiki.py").read_bytes()
    first = snapshot(app)
    assert set_up(app) == {**REPORT, "unchanged": NEW}
    assert snapshot(app) == first


def test_the_commands_in_the_block_run_as_they_are_written(app):
    def execute(command: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, *shlex.split(command)], cwd=app, capture_output=True, text=True, encoding="utf-8")

    set_up(app, "--name", "agent-wiki")
    (app / "pay.ts").write_text("x\n")
    (app / "agent-wiki/payment.md").write_text("---\nsummary: Payments\ncovers: [pay.ts]\n---\n## Rules\n- Never a float.\n")
    ask, check = re.findall(r"`python3 ([^`]+)`", (app / "AGENTS.md").read_text(encoding="utf-8"))
    ask = ask.replace("<what you will do, and other words for the things it touches>", "round the amount up, float")
    said = execute(ask.replace("<files you will touch, if you know them>", "pay.ts"))
    assert (said.stdout, said.returncode, said.stderr) == ("agent-wiki/payment.md  recheck: never checked\n  Rules\n  - Never a float.\n", 0, "")
    assert "<" not in ask.replace("<files you will touch, if you know them>", "") + check
    problems = execute(check)
    assert (problems.returncode, problems.stderr) == (1, "")
    checked = execute(re.search(r"Then run `python3 ([^`]+)`", problems.stdout).group(1))
    assert (checked.returncode, checked.stderr, execute(check).stdout) == (0, "", "ok: 1 page\n")


def test_the_block_stays_under_250_words():
    assert len(block().split()) < 250


def test_the_block_tells_both_agents_who_writes_the_pages():
    """An agent that hands out work has not loaded the skill, so the block is all that it and its worker have read. The second half
    must not sound like something to pass on: most agents told their worker "write the pages yourself", as an earlier wording had it."""
    rule = next(line for line in block("agent-wiki").split("\n") if "`Wiki:` line" in line)
    assert "When you work for another agent" in rule and "change nothing in `agent-wiki/`" in rule
    assert "When you give work to another agent,** tell it to do just that" in rule
    assert "write the pages yourself, from its reply and from what the user said" in rule  # which a worker does not always pass back


def test_the_block_asks_for_a_line_or_a_wider_one():
    """Each part was won on the bench: without "or widen one" a rule that a page nearly has was written a second time, in 6 of 9 runs;
    without "even if no code changed" a trial that brought nothing was forgotten, in 3 of 6; without the last sentence most agents
    told about their own code."""
    rule = next(line for line in block().split("\n") if line.startswith("- **Add a line"))
    assert rule.startswith("- **Add a line, or widen one,** when the user gave a rule or a reason that the code cannot show, or something failed")
    assert "even if no code changed" in rule and rule.endswith("Otherwise add nothing: explain your own choices in the code.")


def test_the_block_is_written_the_way_a_formatter_leaves_it():
    first, second, *_, before_last, last = block().split("\n")
    assert (first.startswith("<!-- BEGIN"), second, before_last, last.startswith("<!-- END")) == (True, "", "", True)


def test_the_script_asks_linters_formatters_and_type_checkers_to_pass_it_by():
    text = (SKILL_DIR / "template" / "wiki.py").read_text(encoding="utf-8")
    assert text.startswith('# flake8: noqa\n# fmt: off\n# type: ignore\n"""Written by the project-wiki skill')


# The block in AGENTS.md


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_only_the_block_changes(app, newline):
    text = f"\ufeff# App  \n\nRules.\n{OLD_BLOCK}\nAfter it, without a last newline".replace("\n", newline)
    (app / "AGENTS.md").write_bytes(text.encode())
    assert set_up(app) == {**REPORT, "created": NEW[1:], "updated": ["AGENTS.md"]}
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
    files = ["AGENTS.md", "agent-wiki/.gitattributes", "agent-wiki/wiki.py"]
    assert set_up(app, "--name", "agent-wiki")["created"] == files
    text = (app / "AGENTS.md").read_text(encoding="utf-8")
    assert "python3 agent-wiki/wiki.py check" in text and not re.search(r"(?<!agent-)wiki/", text)
    assert set_up(app)["unchanged"] == files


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
    assert set_up(app, "--name", "wiki")["unchanged"] == NEW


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
    assert set_up(app)["created"] == NEW


def test_a_folder_that_holds_only_files_for_git_is_used(app):
    for name in (".gitignore", ".gitattributes"):
        (app / "wiki" / name).parent.mkdir(exist_ok=True)
        (app / "wiki" / name).write_text("# ours\n", encoding="utf-8")
    assert "wiki/wiki.py" in set_up(app)["created"]


def test_a_run_that_was_stopped_can_be_run_again(app):
    set_up(app)
    (app / "wiki/wiki.py").unlink()  # it is written after .gitattributes
    (app / "AGENTS.md").unlink()
    assert set_up(app) == {**REPORT, "created": ["AGENTS.md", "wiki/wiki.py"], "unchanged": ["wiki/.gitattributes"]}


def test_an_older_script_of_ours_is_replaced_and_the_pages_stay(app):
    set_up(app)
    current = (app / "wiki/wiki.py").read_bytes()
    (app / "wiki/wiki.py").write_text('"""Written by the project-wiki skill. An older one."""\n')
    (app / "wiki/payment.md").write_text("mine")
    assert set_up(app) == {**REPORT, "updated": ["wiki/wiki.py"], "unchanged": NEW[:2]}
    assert ((app / "wiki/wiki.py").read_bytes(), (app / "wiki/payment.md").read_text()) == (current, "mine")


def older(app: Path, records: str) -> None:
    """A wiki of 2026: what was compared stood in one file, and two branches that compared the same page were in conflict there."""
    set_up(app)
    (app / "pay.ts").write_text("x\n")
    (app / "stock.ts").write_text("changed since then\n")
    for name, path in (("payment", "pay.ts"), ("stock", "stock.ts")):
        (app / f"wiki/{name}.md").write_text(f"---\nsummary: About {name}\ncovers: [{path}]\n---\n## Rules\n- x\n")
    (app / "wiki/checked.json").write_text(records)


def test_an_older_wiki_keeps_what_it_knows(app):
    now = hashlib.sha256(b"x\n").hexdigest()[:16]
    (app / "notes.md").write_text("x\n")
    older(app, json.dumps({"payment": {"pay.ts": now}, "stock": {"stock.ts": "0123456789abcdef"}, "gone": {"gone.ts": now}, "../notes": {"pay.ts": now}}))
    assert set_up(app) == {**REPORT, "unchanged": NEW, "removed": ["wiki/checked.json"]}
    assert not (app / "wiki/checked.json").exists()
    assert sorted(path.name.split(".")[0] for path in (app / "wiki/checked").iterdir()) == ["payment", "stock"]
    assert sorted(path.name for path in (app / "wiki").iterdir() if path.is_file()) == [".gitattributes", "payment.md", "stock.md", "wiki.py"]
    result = subprocess.run([sys.executable, "wiki/wiki.py", "check"], cwd=app, capture_output=True, text=True)
    assert [line for line in result.stdout.splitlines() if line.startswith("recheck")] == ["recheck  wiki/stock.md  stock.ts changed"]
    assert set_up(app) == {**REPORT, "unchanged": NEW}


def test_a_branch_from_before_the_update_does_not_undo_newer_comparisons(app):
    """It still brings its `checked.json` when it is merged, and knows the files as they were when it began."""
    older(app, json.dumps({"payment": {"pay.ts": "0123456789abcdef"}}))
    wiki = [sys.executable, "wiki/wiki.py"]
    subprocess.run([*wiki, "checked", "payment", "stock"], cwd=app, check=True, capture_output=True)
    assert set_up(app)["removed"] == ["wiki/checked.json"]
    assert subprocess.run([*wiki, "check"], cwd=app, capture_output=True, text=True).stdout == "ok: 2 pages\n"
    subprocess.run([*wiki, "checked", "payment"], cwd=app, check=True, capture_output=True)
    assert sorted(path.name.split(".")[0] for path in (app / "wiki/checked").iterdir()) == ["payment", "stock"]


@pytest.mark.parametrize("records", ["", "<<<<<<< HEAD\n{}\n=======\n", "[]", '{"payment": "x"}'])
def test_older_records_that_cannot_be_read_stop_it_before_it_writes(app, records):
    older(app, records)
    (app / "wiki/wiki.py").write_text('"""Written by the project-wiki skill. An older one."""\n')
    before = snapshot(app)
    result = run(app)
    assert (result.returncode, "wiki/checked.json" in result.stderr, result.stdout) == (1, True, "")
    assert snapshot(app) == before


def test_a_wiki_that_lost_its_script_gets_it_back(app):
    set_up(app)
    (app / "wiki/payment.md").write_text("---\nsummary: Payments\n---\n## Rules\n- x\n")
    subprocess.run([sys.executable, "wiki/wiki.py", "checked", "payment"], cwd=app, check=True, capture_output=True)
    (app / "wiki/wiki.py").unlink()
    refused = run(app, "--name", "agent-wiki")
    assert (refused.returncode, "wiki/" in refused.stderr) == (1, True)
    assert set_up(app) == {**REPORT, "created": ["wiki/wiki.py"], "unchanged": NEW[:2]}


FOR_GIT = "index.md merge=union\nchecked/* linguist-generated\n"


@pytest.mark.parametrize("before, after", [
    (None, FOR_GIT),
    ("*.md text", "*.md text\n" + FOR_GIT),
    ("index.md merge=union\n*.md text\n", "index.md merge=union\n*.md text\nchecked/* linguist-generated\n"),
    ("checked/* linguist-generated\r\nindex.md merge=union\r\n", "checked/* linguist-generated\r\nindex.md merge=union\r\n"),
])
def test_git_is_told_about_the_files_that_the_script_writes(app, before, after):
    """It keeps the lines of both sides in the index, and `check` puts that right. The project's own lines in that file stay."""
    set_up(app)
    path = app / "wiki/.gitattributes"
    path.unlink()
    if before is not None:
        path.write_bytes(before.encode())
    kind = "created" if before is None else "unchanged" if before == after else "updated"
    assert "wiki/.gitattributes" in set_up(app)[kind]
    assert path.read_bytes().decode() == after
    assert "wiki/.gitattributes" in set_up(app)["unchanged"]


def test_a_record_counts_as_a_file_that_nobody_reads(app):
    """GitHub folds such a file in a pull request: what people read there is the page."""
    subprocess.run(["git", "init", "-q", str(app)], check=True)
    set_up(app)
    asked = subprocess.run(["git", "-C", str(app), "check-attr", "linguist-generated", "--", "wiki/checked/payment.0123abcd", "wiki/payment.md"],
                           capture_output=True, text=True, check=True)
    assert [line.rsplit(": ", 1)[1] for line in asked.stdout.splitlines()] == ["set", "unspecified"]


def test_an_agents_md_that_leads_out_of_the_project_is_refused(app):
    (app.parent / "shared.md").write_text("# For all my projects\n")
    os.symlink("../shared.md", app / "AGENTS.md")
    result = run(app)
    assert (result.returncode, "outside the project" in result.stderr) == (1, True)
    assert ((app.parent / "shared.md").read_text(), (app / "wiki").exists()) == ("# For all my projects\n", False)


def test_a_link_inside_the_project_is_followed(app):
    (app / "CLAUDE.md").write_text("# App\n")
    os.symlink("CLAUDE.md", app / "AGENTS.md")
    assert set_up(app) == {**REPORT, "created": NEW[1:], "updated": ["AGENTS.md"]}
    assert (app / "CLAUDE.md").read_text(encoding="utf-8") == f"# App\n\n{block()}\n"


@pytest.mark.skipif(os.geteuid() == 0, reason="root may write everywhere")
def test_a_folder_that_cannot_be_written_is_said_without_a_traceback(app):
    app.chmod(0o555)
    result = run(app)
    app.chmod(0o755)
    assert (result.stdout, result.returncode, "Traceback" in result.stderr) == ("", 1, False)
    assert "wiki" in result.stderr


@pytest.mark.skipif(os.geteuid() == 0, reason="root may write everywhere")
def test_a_run_that_is_stopped_leaves_no_block_without_its_script(app):
    (app / "wiki").mkdir(mode=0o555)
    assert run(app).returncode == 1
    assert snapshot(app) == {}


# Claude Code reads AGENTS.md only when no CLAUDE.md is in the way


def mend(by: str, add: str, to: str) -> dict:
    return {"by": by, "add": add, "to": to}


@pytest.mark.parametrize("files, hidden", [
    ({}, None),
    ({"app/CLAUDE.md": "# App"}, mend("CLAUDE.md", "@AGENTS.md", "CLAUDE.md")),
    ({"app/.claude/CLAUDE.md": "x"}, mend(".claude/CLAUDE.md", "@../AGENTS.md", ".claude/CLAUDE.md")),
    ({"app/.claude/CLAUDE.md": "@AGENTS.md"}, mend(".claude/CLAUDE.md", "@../AGENTS.md", ".claude/CLAUDE.md")),
    ({"app/CLAUDE.local.md": "x"}, mend("CLAUDE.local.md", "@AGENTS.md", "CLAUDE.local.md")),
    ({"CLAUDE.md": "x"}, mend("../CLAUDE.md", "@AGENTS.md", "CLAUDE.md")),
    ({"app/CLAUDE.md": "See `@AGENTS.md` and mail@AGENTS.md"}, mend("CLAUDE.md", "@AGENTS.md", "CLAUDE.md")),
    ({"app/CLAUDE.md": "@docs/AGENTS.md"}, mend("CLAUDE.md", "@AGENTS.md", "CLAUDE.md")),
    ({"app/CLAUDE.md": "@AGENTS.md\n"}, None),
    ({"app/CLAUDE.md": "# App\n\nSee @./AGENTS.md first", "CLAUDE.md": "x", "app/CLAUDE.local.md": "x"}, None),
    ({"app/.claude/CLAUDE.md": "@../AGENTS.md"}, None),
    ({"CLAUDE.md": "@app/AGENTS.md"}, None),
    ({".claude/CLAUDE.md": "the user's own"}, None),
])
def test_what_hides_the_block_from_claude_is_named_with_the_line_that_mends_it(app, files, hidden):
    from setup import hidden_from_claude

    for path, text in files.items():
        (app.parent / path).parent.mkdir(exist_ok=True)
        (app.parent / path).write_text(text)
    assert hidden_from_claude(app, home=app.parent) == hidden
    if hidden:
        with (app / hidden["to"]).open("a") as file:
            file.write(f"\n{hidden['add']}\n")
        assert hidden_from_claude(app, home=app.parent) is None


def test_a_claude_md_that_is_a_link_to_agents_md_does_not_hide_it(app):
    from setup import hidden_from_claude

    (app / "AGENTS.md").write_text("x")
    os.symlink("AGENTS.md", app / "CLAUDE.md")
    assert hidden_from_claude(app, home=app.parent) is None


def test_the_report_names_the_file_that_hides_the_block(app):
    (app / "CLAUDE.md").write_text("# App\n")
    assert set_up(app)["hidden_from_claude"] == mend("CLAUDE.md", "@AGENTS.md", "CLAUDE.md")
    assert (app / "CLAUDE.md").read_text() == "# App\n"


def test_a_tracked_agents_md_gets_the_block_and_nothing_is_kept_out_of_git(app):
    git(app, "init", "-q")
    (app / "AGENTS.md").write_text("# App\n")
    git(app, "add", "AGENTS.md")
    assert set_up(app) == {**REPORT, "created": NEW[1:], "updated": ["AGENTS.md"]}
    assert git(app, "status", "--short") == "AM AGENTS.md\n?? wiki/\n"


# --local


FIRST = ["AGENTS.md", "wiki/.gitignore", "wiki/wiki.py"]


def private(app: Path) -> Path:
    """A project with a commit, and with a local wiki that holds a private page."""
    git(app, "init", "-q")
    git(app, "commit", "-qm", "x", "--allow-empty")
    set_up(app, "--local")
    (app / "wiki/people.md").write_text("private")
    return app


def test_local_keeps_the_wiki_and_a_new_agents_md_out_of_git(app):
    git(app, "init", "-q")
    exclude = app / ".git/info/exclude"
    exclude.parent.mkdir(exist_ok=True)
    exclude.write_bytes(b"*.tmp\r\ncaf\xe9.log")  # not UTF-8, and without a last newline
    assert set_up(app, "--local") == {**LOCAL, "created": FIRST, "excluded": ["/AGENTS.md"]}
    (app / "wiki/people.md").write_text("private")
    assert visible(app) == ""
    assert exclude.read_bytes() == b"*.tmp\r\ncaf\xe9.log\n/AGENTS.md\n"
    assert set_up(app, "--local") == {**LOCAL, "unchanged": FIRST, "excluded": ["/AGENTS.md"]}
    assert exclude.read_bytes() == b"*.tmp\r\ncaf\xe9.log\n/AGENTS.md\n"


def test_local_leaves_a_tracked_agents_md_alone_also_on_a_later_run(app):
    git(app, "init", "-q")
    (app / "AGENTS.md").write_text("# App\n")
    (app / "CLAUDE.md").write_text("# App\n")  # it hides AGENTS.md, but there is no block in it
    git(app, "add", ".")
    git(app, "commit", "-qm", "x")
    files = ["agent-wiki/.gitignore", "agent-wiki/wiki.py"]
    assert set_up(app, "--local", "--name", "agent-wiki") == {**LOCAL, "created": files, "block_left_out": True}
    assert set_up(app) == {**LOCAL, "unchanged": files, "block_left_out": True}
    assert ((app / "AGENTS.md").read_text(), visible(app)) == ("# App\n", "")


@pytest.mark.parametrize("name", ["app", "[2026] course", "a*b", "what?", "back\\slash", "แอป"])
def test_local_works_in_a_folder_of_a_repository_whatever_its_name(tmp_path, name):
    git(tmp_path, "init", "-q")
    (tmp_path / name).mkdir()
    report = set_up(tmp_path / name, "--local")
    assert (report["block_left_out"], len(report["excluded"])) == (False, 1)
    (tmp_path / name / "wiki/people.md").write_text("private")
    assert visible(tmp_path) == ""


def test_local_works_in_a_worktree(app, tmp_path):
    git(app, "init", "-q")
    git(app, "commit", "-qm", "x", "--allow-empty")
    git(app, "worktree", "add", "-q", str(tmp_path / "other"))
    shutil.rmtree(app / ".git/info", ignore_errors=True)  # a repository made without git's templates has none
    assert set_up(tmp_path / "other", "--local")["excluded"] == ["/AGENTS.md"]
    assert visible(tmp_path / "other") == ""


def test_a_local_wiki_that_gets_another_name_stays_local(app):
    (private(app) / "wiki").rename(app / "agent-wiki")
    assert visible(app) == ""
    assert set_up(app) == {**LOCAL, "updated": ["AGENTS.md"], "unchanged": ["agent-wiki/.gitignore", "agent-wiki/wiki.py"],
                           "excluded": ["/AGENTS.md"]}
    assert visible(app) == ""


def test_a_local_wiki_can_be_shared_later(app):
    (private(app) / "wiki/.gitignore").unlink()
    (app / ".git/info/exclude").unlink()
    assert set_up(app) == {**REPORT, "created": ["wiki/.gitattributes"], "unchanged": ["AGENTS.md", "wiki/wiki.py"]}
    assert visible(app).split("\n") == ["?? AGENTS.md", "?? wiki/.gitattributes", "?? wiki/people.md", "?? wiki/wiki.py", ""]


def test_a_local_run_that_was_stopped_can_be_run_again(app):
    (app / "wiki").mkdir()
    (app / "wiki/.gitignore").write_text("*\n")  # the first file it writes
    assert set_up(app) == {**LOCAL, "created": ["AGENTS.md", "wiki/wiki.py"], "unchanged": ["wiki/.gitignore"]}


def test_a_gitignore_of_the_projects_own_does_not_make_the_wiki_local(app):
    set_up(app)
    (app / "wiki/.gitignore").write_text("*.tmp\n")
    assert set_up(app) == {**REPORT, "unchanged": NEW}


def test_a_wiki_that_was_local_before_there_was_a_repository_stays_out_of_it(app):
    assert set_up(app, "--local") == {**LOCAL, "created": FIRST}
    git(app, "init", "-q")
    assert visible(app) == "?? AGENTS.md\n"
    assert set_up(app)["excluded"] == ["/AGENTS.md"]
    assert visible(app) == ""


def test_an_agents_md_that_the_project_ignores_needs_no_line(app):
    git(app, "init", "-q")
    (app / ".gitignore").write_text("AGENTS.md\n")
    assert set_up(app, "--local") == {**LOCAL, "created": FIRST}
    assert visible(app) == "?? .gitignore\n"


@pytest.mark.parametrize("template", ["", "--template="])  # without git's templates there is no info/exclude
def test_the_block_is_left_out_when_git_would_show_agents_md_all_the_same(app, template):
    git(app, "init", "-q", *filter(None, [template]))
    (app / ".gitignore").write_text("*\n!*/\n!*.md\n!*.py\n")  # takes back in what info/exclude leaves out
    exclude = app / ".git/info/exclude"
    before = exclude.read_bytes() if exclude.exists() else None
    assert set_up(app, "--local") == {**LOCAL, "created": FIRST[1:], "block_left_out": True}
    (app / "wiki/people.md").write_text("private")
    assert (visible(app), exclude.read_bytes() if exclude.exists() else None) == ("", before)


@pytest.mark.skipif(os.geteuid() == 0, reason="root may write everywhere")
def test_the_block_is_left_out_when_info_exclude_cannot_be_written(app):
    git(app, "init", "-q")
    info = app / ".git/info"
    info.mkdir(exist_ok=True)
    (info / "exclude").write_text("*.log\n")
    (info / "exclude").chmod(0o444)
    info.chmod(0o555)
    assert set_up(app, "--local") == {**LOCAL, "created": FIRST[1:], "block_left_out": True}
    info.chmod(0o755)
    assert visible(app) == ""


def test_local_does_not_write_through_a_link_to_a_tracked_file(app):
    git(app, "init", "-q")
    (app / "[docs]").mkdir()
    (app / "[docs]/rules.md").write_text("# App\n")
    git(app, "add", ".")
    os.symlink("[docs]/rules.md", app / "AGENTS.md")
    report = set_up(app, "--local")
    assert (report["block_left_out"], report["excluded"], (app / "[docs]/rules.md").read_text()) == (True, [], "# App\n")


def test_local_knows_a_tracked_agents_md_that_is_spelled_in_another_case(app):
    (app / "agents.md").write_text("# App\n")
    if not (app / "AGENTS.md").exists():
        pytest.skip("this disk tells upper from lower case")
    git(app, "init", "-q")
    git(app, "add", "agents.md")
    assert set_up(app, "--local")["block_left_out"] is True
    assert (app / "agents.md").read_text() == "# App\n"


def test_local_refuses_a_wiki_that_git_tracks(app):
    git(app, "init", "-q")
    set_up(app)
    git(app, "add", ".")
    before = snapshot(app)
    result = run(app, "--local")
    assert (result.returncode, "git" in result.stderr) == (1, True)
    assert snapshot(app) == before
    assert "AGENTS.md" not in ((app / ".git/info/exclude").read_text() if (app / ".git/info/exclude").exists() else "")


def test_a_broken_block_is_refused_before_anything_is_written(app):
    git(app, "init", "-q")
    (app / "AGENTS.md").write_text("<!-- BEGIN:project-wiki (x) -->\nold\n")
    exclude = app / ".git/info/exclude"
    before = (snapshot(app), exclude.read_bytes() if exclude.exists() else None)
    assert run(app, "--local").returncode == 1
    assert (snapshot(app), exclude.read_bytes() if exclude.exists() else None) == before


@pytest.mark.parametrize("env, reason", [({"GIT_TEST_ASSUME_DIFFERENT_OWNER": "1"}, "dubious ownership"), ({"PATH": "/nowhere"}, "git is not installed")])
def test_local_is_refused_when_there_is_a_repository_and_git_does_not_answer(app, env, reason):
    git(app, "init", "-q")
    result = run(app, "--local", env=env)
    assert (result.stdout, result.returncode, reason in result.stderr, "Traceback" in result.stderr) == ("", 1, True, False)
    assert snapshot(app) == {}
    assert json.loads(run(app, env=env).stdout) == {**REPORT, "created": NEW}


def test_a_computer_without_git_can_use_it(app, tmp_path):
    result = run(app, "--local", env={"PATH": str(tmp_path)})
    assert (result.returncode, result.stderr) == (0, "")
    assert json.loads(result.stdout) == {**LOCAL, "created": FIRST}
