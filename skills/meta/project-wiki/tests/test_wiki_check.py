import hashlib
import os
import re
import subprocess
from datetime import date, timedelta
from pathlib import Path

import pytest

from conftest import lines

TODAY = date.today().isoformat()


def snapshot(project) -> dict[str, bytes]:
    return {str(path.relative_to(project.root)): path.read_bytes() for path in project.root.rglob("*") if path.is_file()}


def test_a_page_is_named_until_it_is_checked_again(project):
    project.page("payment")
    assert "recheck  wiki/payment.md  never checked" in project.run("check").stdout
    assert project.run("checked", "payment").returncode == 0
    assert (project.run("check").stdout, project.run("check").returncode) == ("ok: 1 page\n", 0)
    project.write("src/pay.ts", "export const fee = 2\n")
    result = project.run("check")
    assert (result.stdout, result.returncode) == ("recheck  wiki/payment.md  src/pay.ts changed\n", 1)
    assert project.run("for", "src/pay.ts").stdout == "wiki/payment.md  Payments  recheck: src/pay.ts changed\n"


# What counts as a change


def test_other_line_endings_are_not_a_change(project):
    project.page("payment")
    project.run("checked", "payment")
    project.write("src/pay.ts", "export const fee = 1\r\n")
    assert project.run("check").stdout == "ok: 1 page\n"


def test_a_covered_file_that_is_gone_is_named(project):
    project.page("payment")
    project.run("checked", "payment")
    (project.root / "src/pay.ts").unlink()
    result = project.run("check")
    assert (result.stdout, result.returncode) == ("gone  wiki/payment.md  src/pay.ts is not there\n", 1)
    assert project.run("for", "src/pay.ts").stdout == "wiki/payment.md  Payments  recheck: src/pay.ts is not there\n"


def test_a_pattern_in_covers_is_named_as_one(project):
    project.page("payment", covers="[src/*.ts]")
    assert lines(project.run("check"), "gone") == ["gone  wiki/payment.md  src/*.ts is not there (patterns work only in `about`)"]


def test_a_path_added_to_covers_is_not_checked_yet(project):
    project.write("src/refund.ts", "x\n")
    project.page("payment")
    project.run("checked", "payment")
    project.page("payment", covers="[src/pay.ts, src/refund.ts]")
    assert lines(project.run("check"), "recheck") == ["recheck  wiki/payment.md  src/refund.ts was never checked"]


@pytest.mark.parametrize("path, seen", [
    ("src/new.ts", True), ("src/deep/new.ts", True), ("src/build/release.sh", True), ("other/new.ts", False),
    ("src/node_modules/x/index.js", False), ("src/__pycache__/x.pyc", False), ("src/venv/x.py", False), ("src/.DS_Store", False), ("src/.env", False), ("src/.next/x.js", False),
    ("src/deep/dist/x.js", False), ("src/app.tsbuildinfo", False), ("src/generated/x.ts", False), ("src/deep/generated/x.ts", True),
])
def test_a_covered_folder_changes_with_the_files_a_person_wrote(project, path, seen):
    project.write(".gitignore", "dist/\n*.tsbuildinfo\n/src/generated\n")
    project.page("payment", covers="[src]")
    project.run("checked", "payment")
    project.write(path, "x\n")
    assert project.run("check").stdout == ("recheck  wiki/payment.md  src changed\n" if seen else "ok: 1 page\n")


IGNORE = """\
# a comment
*.log
!keep.log
out/
/top.txt
deep/*.gen
tmp/**
!tmp/keep.txt
**/cache/*.bin
a/**/z.txt
file[0-9].txt
?.gif
#x
/only
other/
"""


def test_a_covered_folder_holds_the_files_that_git_would_list(project, tmp_path):
    import wiki

    names = """x.log keep.log out/a.ts deep/out/a.ts deep/x.gen deep/deep/x.gen top.txt deep/top.txt tmp/a.txt tmp/keep.txt tmp/b/keep.txt
        cache/a.bin deep/cache/a.bin deep/cache/b/a.bin a/z.txt a/b/z.txt a/b/c/z.txt b/a/z.txt file1.txt filex.txt only/a.ts deep/only/a.ts
        other deep/other/a.ts nested/x.log nested/x.md nested/y.md nested/sub/y.md เงิน/ก.log เงิน/ก.ts out/keep.log g.gif ก.gif #x""".split()
    for name in names:
        project.write(f"src/{name}", "x\n")
    project.write("src/.gitignore", IGNORE)
    project.write("src/nested/.gitignore", "\ufeff!x.log\n/y.md\n")
    (project.root / "src/deep/.gitignore").write_bytes(b"caf\xe9\n")  # not UTF-8
    project.write(".gitignore", "x.md\r\n\r\nfilex.txt  \r\n")
    (tmp_path / ".gitignore").write_text("pay.ts\n")  # above the repository: git does not read it
    git = ["git", "-C", str(project.root), "-c", "core.excludesFile=", "-c", "core.quotePath=false"]
    subprocess.run([*git, "init", "-q"], check=True)
    listed = subprocess.run([*git, "ls-files", "-co", "--exclude-standard", "src"], check=True, capture_output=True, text=True, encoding="utf-8")
    ours = [path.relative_to(project.root).as_posix() for path in wiki.files_in(project.root, project.root / "src")]
    assert sorted(ours) == sorted(name for name in listed.stdout.splitlines() if not name.endswith(".gitignore"))
    assert {"src/keep.log", "src/pay.ts", "src/ก.gif"} <= set(ours) and len(ours) < len(names)


def test_a_gitignore_counts_from_the_top_of_the_repository(project, tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / ".gitignore").write_text("*.tsbuildinfo\n/project/src/made\n")
    project.page("payment", covers="[src]")
    project.run("checked", "payment")
    project.write("src/app.tsbuildinfo", "x\n")
    project.write("src/made/x.ts", "x\n")
    assert project.run("check").stdout == "ok: 1 page\n"


@pytest.mark.parametrize("ignore, rules", [
    (".gitignore", "made/\n*.log\n"), (".gitignore", "*\n"), ("src/made/.gitignore", "*\n"), ("src/made/.gitignore", "*\n!.gitignore\n"),
])
def test_an_ignored_folder_counts_when_covers_names_it(project, ignore, rules):
    project.write(ignore, rules)
    project.write("src/made/x.ts", "1\n")
    project.write("src/pay.log", "1\n")
    project.page("payment", covers="[src/made, src/pay.log]")
    project.run("checked", "payment")
    project.write("src/made/x.ts", "2\n")
    project.write("src/pay.log", "2\n")
    assert project.run("check").stdout.splitlines() == ["recheck  wiki/payment.md  src/made changed", "recheck  wiki/payment.md  src/pay.log changed"]


def test_a_covered_folder_changes_when_a_file_gets_another_name_or_text(project):
    project.page("payment", covers="[src]")
    project.run("checked", "payment")
    (project.root / "src/pay.ts").rename(project.root / "src/charge.ts")
    assert project.run("check").stdout == "recheck  wiki/payment.md  src changed\n"
    project.run("checked", "payment")
    project.write("src/charge.ts", "export const fee = 2\n")
    assert project.run("check").stdout == "recheck  wiki/payment.md  src changed\n"


def test_a_file_that_cannot_be_read_counts_by_its_name(project):
    os.symlink("nowhere.ts", project.root / "src" / "broken.ts")
    project.page("payment", covers="[src]")
    assert project.run("checked", "payment").returncode == 0
    assert project.run("check").stdout == "ok: 1 page\n"
    (project.root / "src/broken.ts").unlink()
    assert project.run("check").stdout == "recheck  wiki/payment.md  src changed\n"


# What a page is about: to be read for it, and not wrong because of it


def test_a_change_in_what_a_page_is_about_asks_for_nothing(project):
    project.write("docs/guide.md", "1\n")
    project.page("payment", about="[docs, 'src/**']")
    project.run("checked", "payment")
    project.write("docs/guide.md", "2\n")
    project.write("docs/new.md", "x\n")
    project.write("src/new.ts", "x\n")
    assert project.run("check").stdout == "ok: 1 page\n"
    assert project.run("for", "docs/guide.md").stdout == "wiki/payment.md  Payments\n"
    project.write("src/pay.ts", "export const fee = 2\n")
    assert project.run("check").stdout == "recheck  wiki/payment.md  src/pay.ts changed\n"


@pytest.mark.parametrize("about", ["docs/none.md", "none/*.ts", "src/*/lessons", "**/*.test.ts", "src/**/*.{ts"])
def test_what_a_page_is_about_has_to_be_there(project, about):
    project.write("node_modules/x/a.test.ts", "x\n")  # nobody writes a page about it, and it can be very large
    project.page("payment", about=f"['{about}']")
    problem = f"gone  wiki/payment.md  {about} is not there"
    assert lines(project.run("check"), "gone") == [problem]
    result = project.run("checked", "payment")
    assert (result.stdout.splitlines(), result.returncode) == ([problem, "nothing was written"], 1)


@pytest.mark.parametrize("about", [".github/workflows/*.yml", "**/.storybook/*.ts", "*.json", "src/*", "**/fee*", "src/*/empty"])
def test_a_pattern_finds_what_is_there(project, about):
    (project.root / "src/shop/empty").mkdir(parents=True)
    for name in (".github/workflows/ci.yml", "apps/web/.storybook/main.ts", "package.json", "lib/deep/fees/a.ts"):
        project.write(name, "x\n")
    project.page("payment", about=f"['{about}']")
    assert project.run("checked", "payment").returncode == 0
    assert project.run("check").stdout == "ok: 1 page\n"


def test_a_missing_file_that_a_page_was_about_is_no_reason_to_doubt_the_page(project):
    guide = project.write("docs/guide.md", "x\n")
    project.page("payment", about="[docs/guide.md]")
    project.run("checked", "payment")
    guide.unlink()
    assert project.run("check").stdout == "gone  wiki/payment.md  docs/guide.md is not there\n"
    assert project.run("for", "src/pay.ts").stdout == "wiki/payment.md  Payments\n"


# A page about something outside the code


def test_a_page_that_covers_nothing_goes_by_its_date_whatever_it_is_about(project):
    page = project.page("payment", covers=None, about="[src]", checked="2020-01-01")
    project.run("index")
    assert project.run("check").stdout == "old  wiki/payment.md  checked 2020-01-01, more than 90 days ago\n"
    project.run("checked", "payment")
    assert f"\nchecked: {TODAY}\n" in page.read_text(encoding="utf-8")
    project.write("src/pay.ts", "export const fee = 2\n")
    assert project.run("check").stdout == "ok: 1 page\n"


def test_a_page_without_covers_goes_by_its_date(project):
    limit = (date.today() - timedelta(days=90)).isoformat()
    past = (date.today() - timedelta(days=91)).isoformat()
    for name, checked in [("fresh", TODAY), ("limit", limit), ("past", past), ("very-old", "2020-01-01"), ("undated", None)]:
        project.page(name, covers=None, checked=checked)
    project.run("index")
    assert project.run("check").stdout.splitlines() == [
        f"old  wiki/past.md  checked {past}, more than 90 days ago",
        "recheck  wiki/undated.md  never checked",
        "old  wiki/very-old.md  checked 2020-01-01, more than 90 days ago",
    ]
    assert project.run("checked", "past", "undated", "very-old").returncode == 0
    assert project.run("check").stdout == "ok: 5 pages\n"


# for


def test_for_names_the_pages_of_a_file_and_exits_0(project):
    project.write("src/refund.ts", "x\n")
    project.page("payment")
    project.page("refund", covers="[src/refund.ts, src/pay.ts]", summary="Refunds")
    project.page("hosting", covers=None, summary="Where it runs")
    project.run("checked", "payment")
    result = project.run("for", "src/pay.ts")
    assert (result.stdout, result.returncode) == ("wiki/payment.md  Payments\nwiki/refund.md  Refunds  recheck: never checked\n", 0)
    assert project.run("for", "src/refund.ts").stdout == "wiki/refund.md  Refunds  recheck: never checked\n"
    project.run("checked", "refund")
    project.write("src/pay.ts", "export const fee = 2\n")
    (project.root / "src/refund.ts").unlink()
    assert project.run("for", "src/refund.ts").stdout == (
        "wiki/refund.md  Refunds  recheck: src/refund.ts is not there; src/pay.ts changed\n")


@pytest.mark.parametrize("covers, path", [
    ("[src/pay.ts]", "src"), ("[src/pay.ts]", "src/"), ("[src/pay.ts]", "."), ("[src]", "src/new.ts"), ("[src]", "src/deep/new.ts"),
])
def test_for_takes_folders_and_files_that_are_not_there_yet(project, covers, path):
    project.page("payment", covers=covers)
    project.run("checked", "payment")
    result = project.run("for", path)
    assert (result.stdout, result.returncode) == ("wiki/payment.md  Payments\n", 0)


def test_for_finds_the_page_of_a_folder_that_was_deleted(project):
    old = project.write("src/old/pay.ts", "x\n")
    project.page("payment", covers="[src/old/pay.ts]")
    project.run("checked", "payment")
    old.unlink()
    old.parent.rmdir()
    assert project.run("for", "src/old").stdout == "wiki/payment.md  Payments  recheck: src/old/pay.ts is not there\n"


BESIDE = "wiki/payment.md  Payments  about other files in src\n"


@pytest.mark.parametrize("path, answer", [
    ("src/payout.ts", "no page covers src/payout.ts (not there)\n" + BESIDE),
    ("src/util.ts", "no page covers src/util.ts\n" + BESIDE),
    ("src/pay.ts,", "no page covers src/pay.ts, (not there)\n" + BESIDE),
    ("src/pay.ts:12", "no page covers src/pay.ts:12 (not there)\n" + BESIDE),
    ("src/deep/new.ts", "no page covers src/deep/new.ts (not there)\n"),
    ("srcs/new.ts", "no page covers srcs/new.ts (not there)\n"),
    ("README.md", "no page covers README.md\n"),
])
def test_for_names_the_pages_about_files_beside_one_that_no_page_covers(project, path, answer):
    for name in ("src/util.ts", "README.md", "package.json", "src/sub/a.ts"):
        project.write(name, "x\n")
    project.page("payment")
    project.page("deeper", covers="[src/sub/a.ts]")
    project.page("build", covers="[package.json]")  # the project's own folder is no part of it
    project.run("checked", "payment", "deeper", "build")
    result = project.run("for", path)
    assert (result.stdout, result.returncode) == (answer, 0)


@pytest.mark.parametrize("about, path, named", [
    ("[docs/guide.md]", "docs/guide.md", True), ("[docs/guide.md]", "docs", True), ("[docs/guide.md]", "docs/other.md", False),
    ("[docs/guide.md]", "docs/gui", False),
    ("[docs]", "docs/new/page.md", True), ("\n  - docs\n  - 'src/*/lessons'", "src/shop/lessons/a.ts", True),
    ("[src/*/lessons]", "src/shop/lessons", True), ("[src/*/lessons]", "src/shop/lessons/deep/new.ts", True),
    ("[src/*/lessons]", "src/shop", True), ("[src/*/lessons]", "src", True), ("[src/*/lessons]", ".", True),
    ("[src/*/lessons]", "src/shop/pay.ts", False), ("[src/*/lessons]", "src/new.ts", False), ("[src/*/lessons]", "src/shop/old/lessons/a.ts", False),
    ("['**/*.test.ts']", "new.test.ts", True), ("['**/*.test.ts']", "src/shop/deep/new.test.ts", True),
    ("['**/*.test.ts']", "src/shop", True), ("['**/*.test.ts']", "src/pay.ts", False), ("['**/*/pay.ts']", "src/shop/lessons/a.ts", False),
    ("['src/**/lessons/*.ts']", "src/lessons/a.ts", True), ("['src/**/lessons/*.ts']", "src/shop/old/lessons/a.ts", True),
    ("['src/**/lessons/*.ts']", "src/shop/lessons/a.md", False), ("['src/**']", "src/new.ts", True), ("['src/**']", "docs/guide.md", False),
    ("[src/app/[id]]", "src/app/[id]/page.tsx", True), ("[src/app/[id]]", "src/app/i/page.tsx", False),
    ("[src/app/[id]/*.tsx]", "src/app/[id]/page.tsx", True), ("[src/app/[id]/*.tsx]", "src/app/i/page.tsx", False),
])
def test_for_names_a_page_by_what_it_is_about(project, about, path, named):
    for name in ("docs/guide.md", "docs/other.md", "src/lessons/a.ts", "src/shop/pay.ts", "src/shop/lessons/a.ts", "src/shop/lessons/a.md",
                 "src/shop/old/lessons/a.ts", "src/shop/deep/a.test.ts", "src/app/[id]/page.tsx", "src/app/i/page.tsx", "lib/fee.ts"):
        project.write(name, "x\n")
    project.page("payment", covers="[lib/fee.ts]", about=about)
    assert project.run("checked", "payment").stdout == "ok: 1 page\n"
    result = project.run("for", path)
    assert (result.stdout, result.returncode) == ("wiki/payment.md  Payments\n" if named else f"no page covers {path}{'' if (project.root / path).exists() else ' (not there)'}\n", 0)


def test_for_names_every_page_once_and_first_those_that_cover_a_path(project):
    project.write("src/stock.ts", "x\n")
    project.write("lib/fee.ts", "x\n")
    project.page("payment", covers="[src/pay.ts, lib/fee.ts]")
    project.page("stock", covers="[src/stock.ts]", summary="Stock")
    project.run("checked", "payment", "stock")
    project.write("src/pay.ts", "export const fee = 2\n")
    assert project.run("for", "src/a.ts", "src/stock.ts", "lib/b.ts", "src/a.ts").stdout.splitlines() == [
        "wiki/stock.md  Stock",
        "no page covers src/a.ts (not there), lib/b.ts (not there)",
        "wiki/payment.md  Payments  about other files in src  recheck: src/pay.ts changed",
    ]


@pytest.mark.parametrize("path", ["pay.ts", "src/pay.ts", "../src/pay.ts"])
def test_for_works_from_a_subfolder(project, path):
    project.page("payment")
    project.run("checked", "payment")
    assert project.run("for", path, cwd="src").stdout == "wiki/payment.md  Payments\n"


@pytest.mark.parametrize("path, cwd", [
    ("cards/new.ts", "src"), ("src/cards/new.ts", "src"), ("../src/cards/new.ts", "src"), ("src/cards/deep/er/new.ts", "src"), ("new.ts", "src/cards"),
])
def test_for_finds_a_file_that_is_not_there_yet_from_a_subfolder(project, path, cwd):
    project.write("src/cards/visa.ts", "x\n")
    project.page("payment", covers="[src/cards]")
    project.run("checked", "payment")
    assert project.run("for", path, cwd=cwd).stdout == "wiki/payment.md  Payments\n"


def test_for_takes_an_absolute_path_also_through_a_link_to_the_project(project, tmp_path):
    os.symlink(project.root, tmp_path / "link")
    project.page("payment")
    project.run("checked", "payment")
    for folder in (project.root, tmp_path / "link"):
        assert project.run("for", str(folder / "src" / "pay.ts")).stdout == "wiki/payment.md  Payments\n"
        assert project.run("for", "src/pay.ts", script=str(folder / "wiki" / "wiki.py")).stdout == "wiki/payment.md  Payments\n"


def test_for_refuses_a_path_outside_the_project(project):
    project.page("payment")
    result = project.run("for", "src/pay.ts", "../other/x.ts")
    assert (result.stdout, result.returncode) == ("", 2)
    assert "../other/x.ts is outside the project" in result.stderr


# checked


def records(project) -> dict[str, str]:
    """What the wiki knows about earlier comparisons: the files in checked/, by name."""
    return {path.name: path.read_text(encoding="utf-8") for path in sorted((project.root / "wiki/checked").glob("*"))}


def test_checked_records_what_each_covered_path_is_now(project):
    """A file for each page, and in it a line for each path."""
    project.write("src/คืนเงิน.ts", "x\r\n")
    project.page("refund", covers="[src/คืนเงิน.ts, src/pay.ts]")
    project.page("payment")
    project.page("hosting", covers=None)
    project.run("checked", "refund", "payment", "hosting")
    pay = hashlib.sha256(b"export const fee = 1\n").hexdigest()[:16]
    refund = hashlib.sha256(b"x\n").hexdigest()[:16]
    found = records(project)
    assert [re.sub(r"\.[0-9a-f]{8}$", "", name) for name in found] == ["payment", "refund"]
    assert [re.sub(r"(?m)^[0-9a-f]{16} ", "", text) for text in found.values()] == [f"{pay}\n", f"{pay}\n{refund}\n"]


def test_the_same_comparison_gives_the_same_record(project):
    """So two branches that did the same have the same file."""
    project.page("payment")
    found = []
    for text in ("1\n", "2\n", "1\n"):
        project.write("src/pay.ts", text)
        project.run("checked", "payment")
        found.append(records(project))
    assert found[0] == found[2] != found[1] and [len(each) for each in found] == [1, 1, 1]


def test_no_line_of_a_record_is_in_another(project):
    """Git would take the new file for the old one with another name, and then two branches that both compared the page are in conflict.
    It looks for equal lines, or for equal pieces of 64 bytes in longer ones."""
    paths = [f"src/{'a-long-name-' * 9}{number}.ts" for number in range(4)]
    for path in paths:
        project.write(path, "1\n")
    project.page("payment", covers=f"[{', '.join(paths)}]")
    seen: list[str] = []
    for text in ("1\n", "2\n"):
        project.write(paths[0], text)
        project.run("checked", "payment")
        seen += "".join(records(project).values()).splitlines()
    assert len(set(seen)) == len(seen) == 8 and max(map(len, seen)) < 64


@pytest.mark.parametrize("page, problem", [
    ({"summary": None}, "format  wiki/payment.md  no summary"),
    ({"body": "## Facts\n- ghp_" + "a" * 36 + "\n"}, "secret  wiki/payment.md  github-token"),
    ({"covers": "[src/none.ts]"}, "gone  wiki/payment.md  src/none.ts is not there"),
])
def test_checked_refuses_a_page_with_a_problem_and_writes_nothing(project, page, problem):
    project.page("payment", **page)
    project.page("refund")
    before = snapshot(project)
    result = project.run("checked", "refund", "payment")
    assert (result.stdout.splitlines(), result.returncode) == ([problem, "nothing was written"], 1)
    assert snapshot(project) == before


def test_checked_does_not_mind_a_broken_link(project):
    project.page("payment", body="## Facts\n- [x](none.md)\n")
    assert project.run("checked", "payment").returncode == 0


def test_checked_changes_only_the_date_of_a_page_without_covers(project):
    path = project.page("hosting", covers=None, checked="2020-01-01", body="## Rules\n- x\nchecked: 2020-01-01\n---\n")
    project.run("checked", "hosting")
    assert path.read_bytes().decode() == f"---\nsummary: Payments\nchecked: {TODAY}\n---\n## Rules\n- x\nchecked: 2020-01-01\n---\n"


def test_checked_adds_the_date_as_the_last_line_of_the_header_and_keeps_the_line_endings(project):
    path = project.write("wiki/hosting.md", "\ufeff---\r\nsummary: Hosting\r\nabout:\r\n- src\r\n---\r\n## Rules\r\nchecked: x\r\n")
    assert project.run("checked", "hosting").returncode == 0
    assert path.read_bytes().decode() == (
        f"\ufeff---\r\nsummary: Hosting\r\nabout:\r\n- src\r\nchecked: {TODAY}\r\n---\r\n## Rules\r\nchecked: x\r\n")


@pytest.mark.parametrize("start, newline", [("", "\n"), ("\ufeff", "\r\n")])
def test_checked_takes_the_date_out_of_a_page_with_covers(project, start, newline):
    """The records say whether it is true, and two branches that both write a date are in conflict for nothing."""
    text = start + "---\nsummary: Payments\nchecked: 2020-01-01\ncovers: [src/pay.ts]\n---\n## Rules\n- x\nchecked: 2020-01-01\n---\n".replace("\n", newline)
    path = project.write("wiki/payment.md", text)
    assert project.run("checked", "payment").returncode == 0
    assert path.read_bytes().decode() == text.replace(f"checked: 2020-01-01{newline}covers", "covers")
    assert project.run("check").stdout == "ok: 1 page\n"


def test_checked_does_not_write_a_page_that_stays_the_same(project):
    path = project.page("payment", checked=None)
    os.utime(path, (1, 1))
    project.run("checked", "payment")
    assert path.stat().st_mtime == 1


@pytest.mark.parametrize("name", ["payment", "payment.md", "wiki/payment.md", "./wiki/payment.md", "{root}/wiki/payment.md"])
def test_a_page_can_be_named_in_the_ways_it_is_printed(project, name):
    project.page("payment")
    assert project.run("checked", name.format(root=project.root)).returncode == 0
    assert project.run("check").stdout == "ok: 1 page\n"


@pytest.mark.parametrize("args, message", [
    (["checked", "src/pay.ts"], 'no page "src/pay.ts"\n'), (["checked", "payment", "none"], 'no page "none"\n'),
    (["check", "none"], 'no page "none"\n'),
])
def test_an_unknown_page_is_wrong_use(project, args, message):
    project.page("payment")
    before = snapshot(project)
    result = project.run(*args)
    assert (result.stdout, result.stderr, result.returncode) == ("", message, 2)
    assert snapshot(project) == before


@pytest.mark.parametrize("command", [("checked", "payment"), ("check",)])
def test_the_record_of_a_page_that_is_gone_goes_too(project, command):
    project.page("payment")
    old = project.page("old-name")
    project.run("checked", "payment", "old-name")
    old.unlink()
    for name in ("notes.txt", ".gitkeep", "old-name.txt"):  # not written by the script
        project.write(f"wiki/checked/{name}", "mine\n")
    project.run(*command)
    assert [name.split(".")[0] for name in records(project) if records(project)[name] != "mine\n"] == ["payment"]
    assert list(records(project).values()).count("mine\n") == 3


# check


def test_check_can_look_at_some_pages_only(project):
    project.page("payment")
    project.page("refund")
    result = project.run("check", "refund")
    assert (result.stdout, result.returncode) == ("recheck  wiki/refund.md  never checked\n", 1)
    project.run("checked", "refund")
    result = project.run("check", "refund")
    assert (result.stdout, result.returncode) == ("ok: 1 page\n", 0)


@pytest.mark.parametrize("text", ["", "x", "{}", "a b c\n", "<<<<<<< HEAD\n", "\udcff"])
def test_a_record_that_makes_no_sense_is_none(project, text):
    project.page("payment")
    project.page("refund")
    project.run("checked", "payment", "refund")
    for path in (project.root / "wiki/checked").iterdir():
        path.write_bytes(text.encode("utf-8", "surrogateescape"))
    result = project.run("check")
    assert (lines(result), result.returncode, result.stderr) == (["recheck  wiki/payment.md  never checked", "recheck  wiki/refund.md  never checked"], 1, "")
    assert project.run("checked", "payment").returncode == 0
    assert lines(project.run("check")) == ["recheck  wiki/refund.md  never checked"]


def test_a_page_with_the_records_of_two_branches_is_right_when_one_of_them_knows_each_path(project):
    """And after the next comparison there is one record again."""
    project.write("src/stock.ts", "1\n")
    project.page("payment", covers="[src/pay.ts, src/stock.ts]")
    project.run("checked", "payment")
    kept = {}
    for path in ("src/pay.ts", "src/stock.ts"):
        text = (project.root / path).read_text()
        project.write(path, "2\n")
        project.run("checked", "payment")
        kept |= records(project)
        project.write(path, text)
    for name, text in kept.items():
        project.write(f"wiki/checked/{name}", text)
    project.write("src/pay.ts", "2\n")
    project.write("src/stock.ts", "2\n")
    assert len(records(project)) == 2 and project.run("check").stdout == "ok: 1 page\n"
    project.write("src/pay.ts", "3\n")
    assert lines(project.run("check")) == ["recheck  wiki/payment.md  src/pay.ts changed"]
    project.run("checked", "payment")
    assert len(records(project)) == 1 and project.run("check").stdout == "ok: 1 page\n"


@pytest.mark.skipif(os.geteuid() == 0, reason="root may write everything")
def test_checked_says_when_it_cannot_write(project):
    project.page("payment")
    project.run("checked", "payment")
    project.write("src/pay.ts", "2\n")
    folder = project.root / "wiki/checked"
    folder.chmod(0o555)
    result = project.run("checked", "payment")
    folder.chmod(0o755)
    assert (result.stdout, result.returncode) == ("", 1) and "wiki/checked/payment." in result.stderr


# Running it


@pytest.mark.parametrize("args", [[], ["chek"], ["for"], ["checked"], ["--help"]])
def test_wrong_use_prints_the_four_commands(project, args):
    result = project.run(*args)
    assert result.returncode == 2
    for command in ("for <path>...", "check [page]...", "checked <page>...", "index"):
        assert f"python3 wiki/wiki.py {command}" in result.stderr


@pytest.mark.parametrize("env", [{"LC_ALL": "C"}, {"PYTHONIOENCODING": "ascii"}])
def test_thai_is_printed_whatever_the_locale(project, env):
    project.write("src/ชำระ เงิน.ts", "x\n")
    project.page("payment", covers="[src/ชำระ เงิน.ts]", summary="การชำระเงิน")
    result = project.run("for", "src/ชำระ เงิน.ts", env=env)
    assert (result.stdout, result.stderr) == ("wiki/payment.md  การชำระเงิน  recheck: never checked\n", "")


@pytest.mark.skipif(not Path("/usr/bin/python3").exists(), reason="no system Python")
def test_the_python_that_came_with_the_system_runs_every_command(project):
    project.page("payment", covers="[src]")
    results = [project.run(*args, python="/usr/bin/python3") for args in (["index"], ["checked", "payment"], ["check"], ["for", "src/pay.ts"])]
    assert [(result.returncode, result.stderr) for result in results] == [(0, "")] * 4
    assert results[-1].stdout == "wiki/payment.md  Payments\n"
