import hashlib
import json
import os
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
    assert lines(project.run("check"), "gone") == ["gone  wiki/payment.md  src/*.ts is not there (patterns are not supported)"]


def test_a_path_added_to_covers_is_not_checked_yet(project):
    project.write("src/refund.ts", "x\n")
    project.page("payment")
    project.run("checked", "payment")
    project.page("payment", covers="[src/pay.ts, src/refund.ts]")
    assert lines(project.run("check"), "recheck") == ["recheck  wiki/payment.md  src/refund.ts was never checked"]


@pytest.mark.parametrize("path, seen", [
    ("src/new.ts", True), ("src/deep/new.ts", True), ("src/node_modules/x/index.js", False), ("src/deep/dist/x.js", False),
    ("src/.DS_Store", False), ("src/.env", False), ("src/.next/x.js", False), ("other/new.ts", False),
])
def test_a_covered_folder_changes_with_the_files_a_person_wrote(project, path, seen):
    project.page("payment", covers="[src]")
    project.run("checked", "payment")
    project.write(path, "x\n")
    assert project.run("check").stdout == ("recheck  wiki/payment.md  src changed\n" if seen else "ok: 1 page\n")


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


# A page about something outside the code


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


@pytest.mark.parametrize("covers, path, named", [
    ("[src/pay.ts]", "src", True), ("[src/pay.ts]", "src/", True), ("[src/pay.ts]", ".", True), ("[src]", "src/new.ts", True),
    ("[src]", "src/deep/new.ts", True), ("[src/pay.ts]", "src/pay.tsx", False), ("[src]", "srcs/new.ts", False),
    ("[src/pay.ts]", "other", False), ("[src/payments/x.ts]", "src/pay", False),
])
def test_for_takes_folders_and_files_that_are_not_there_yet(project, covers, path, named):
    project.page("payment", covers=covers)
    project.run("checked", "payment")
    result = project.run("for", path)
    assert (result.stdout, result.returncode) == ("wiki/payment.md  Payments\n" if named else "no page covers these files\n", 0)


@pytest.mark.parametrize("path", ["pay.ts", "src/pay.ts", "../src/pay.ts"])
def test_for_works_from_a_subfolder(project, path):
    project.page("payment")
    project.run("checked", "payment")
    assert project.run("for", path, cwd="src").stdout == "wiki/payment.md  Payments\n"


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


def test_checked_records_one_path_a_line_in_a_fixed_order(project):
    project.write("src/คืนเงิน.ts", "x\r\n")
    project.page("refund", covers="[src/คืนเงิน.ts, src/pay.ts]")
    project.page("payment")
    project.page("hosting", covers=None)
    project.run("checked", "refund", "payment", "hosting")
    pay = hashlib.sha256(b"export const fee = 1\n").hexdigest()[:16]
    refund = hashlib.sha256(b"x\n").hexdigest()[:16]
    assert (project.root / "wiki/checked.json").read_bytes().decode() == (
        "{\n"
        f' "payment": {{\n  "src/pay.ts": "{pay}"\n }},\n'
        f' "refund": {{\n  "src/pay.ts": "{pay}",\n  "src/คืนเงิน.ts": "{refund}"\n }}\n'
        "}\n")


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


def test_checked_changes_only_the_date_line(project):
    path = project.page("payment", checked="2020-01-01", body="## Rules\n- x\nchecked: 2020-01-01\n---\n")
    project.run("checked", "payment")
    assert path.read_bytes().decode() == (
        f"---\nsummary: Payments\ncovers: [src/pay.ts]\nchecked: {TODAY}\n---\n## Rules\n- x\nchecked: 2020-01-01\n---\n")


def test_checked_adds_the_date_as_the_last_line_of_the_header_and_keeps_the_line_endings(project):
    path = project.write("wiki/payment.md", "\ufeff---\r\nsummary: Payments\r\ncovers:\r\n- src/pay.ts\r\n---\r\n## Rules\r\nchecked: x\r\n")
    assert project.run("checked", "payment").returncode == 0
    assert path.read_bytes().decode() == (
        f"\ufeff---\r\nsummary: Payments\r\ncovers:\r\n- src/pay.ts\r\nchecked: {TODAY}\r\n---\r\n## Rules\r\nchecked: x\r\n")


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


def test_checked_drops_the_records_of_pages_that_are_gone(project):
    project.page("payment")
    old = project.page("old-name")
    project.run("checked", "payment", "old-name")
    old.unlink()
    project.run("checked", "payment")
    assert list(json.loads((project.root / "wiki/checked.json").read_text(encoding="utf-8"))) == ["payment"]


# check


def test_check_can_look_at_some_pages_only(project):
    project.page("payment")
    project.page("refund")
    result = project.run("check", "refund")
    assert (result.stdout, result.returncode) == ("recheck  wiki/refund.md  never checked\n", 1)
    project.run("checked", "refund")
    result = project.run("check", "refund")
    assert (result.stdout, result.returncode) == ("ok: 1 page\n", 0)


@pytest.mark.parametrize("text", ['{\n<<<<<<< HEAD\n "payment": {}\n=======\n>>>>>>> other\n}\n', "[]", '{"payment": "x"}', ""])
def test_records_that_cannot_be_read_are_named_and_written_anew(project, text):
    project.page("payment")
    project.page("refund")
    project.run("checked", "payment", "refund")
    project.write("wiki/checked.json", text)
    result = project.run("check")
    assert result.stdout.splitlines() == ["format  wiki/checked.json  cannot be read",
                                          "recheck  wiki/payment.md  never checked", "recheck  wiki/refund.md  never checked"]
    assert (result.returncode, result.stderr) == (1, "")
    assert project.run("checked", "payment").returncode == 0
    assert project.run("check").stdout == "recheck  wiki/refund.md  never checked\n"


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
