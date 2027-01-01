"""`check`: the pages that a change may have made wrong, what changed since somebody compared them, and what to do about it."""
import os
import subprocess

import pytest

import setup
from conftest import GIT, lines

FEE = "export const fee = 1\n"
ADD = ("Did the user give a rule or a reason that the code cannot show, or did something fail that the next agent would try again? "
       "Then add a line for it, or widen one. Otherwise add nothing: explain your own choices in the code.")
CORRECT = ("Correct each sentence that is no longer true. "
           'When a decision was turned round, the old one stays behind "Dropped:", with the reason that it had.')
LEARNED = f"{CORRECT} {ADD} Then run `python3 wiki/wiki.py checked {{}}`.\n"
NEW_GROUND = f"No page covers what you changed. {ADD}\n"
COMMITTED = ("Changed in commits: stock. If one of those commits is yours, or the wiki is your task, run `python3 wiki/wiki.py check <page>...`: "
             "it shows each page below what changed. Leave the other pages, and say so in your reply.\n")


@pytest.fixture
def repo(project):
    """Two pages about two files, compared and committed."""
    project.write("lib/stock.ts", "export const pieces = 5\n")
    project.page("payment", body="## Rules\n- Amounts are integers.\n## Facts\n- The bank closes\n  at 22:00.\n")
    project.page("stock", covers="[lib/stock.ts]", summary="Stock", body="## Pitfalls\n- Reserve first.\n")
    project.run("checked", "payment", "stock")
    project.commit()
    return project


def test_my_change_brings_the_page_and_not_the_change(repo):
    """Whoever made the change knows it. A short answer also gets through `| tail -15`, which many agents add."""
    repo.write("src/pay.ts", "export const fee = 2\n\nexport const tax = 7\n")
    result = repo.run("check")
    assert (result.stdout, result.returncode) == ("""\
recheck  wiki/payment.md  src/pay.ts changed
  The page says:
    Rules: Amounts are integers.
    Facts: The bank closes
      at 22:00.
""" + LEARNED.format("payment"), 1)


def test_a_page_that_is_named_stands_below_the_change(repo):
    repo.write("src/pay.ts", "export const fee = 2\n\nexport const tax = 7\n")
    result = repo.run("check", "payment")
    assert (result.stdout, result.returncode) == ("""\
recheck  wiki/payment.md  src/pay.ts changed
    src/pay.ts
    -export const fee = 1
    +export const fee = 2
    +export const tax = 7
  The page says:
    Rules: Amounts are integers.
    Facts: The bank closes
      at 22:00.
""" + LEARNED.format("payment"), 1)


def test_the_change_is_everything_since_the_page_was_checked(repo):
    """Also what is committed by now, and nothing from before."""
    repo.write("src/pay.ts", "export const fee = 2\n")
    repo.run("checked", "payment")
    repo.commit()
    repo.write("src/pay.ts", "export const fee = 2\nexport const tax = 7\n")
    repo.commit()
    repo.write("src/pay.ts", "export const fee = 2\nexport const tax = 7\nexport const tip = 0\n")
    assert "    src/pay.ts\n    +export const tax = 7\n    +export const tip = 0\n  The page says:" in repo.run("check", "payment").stdout


def test_new_deleted_and_strange_files_of_a_covered_folder_are_named(repo):
    repo.write("src/old.sql", "-- a comment\nselect 1\n")
    repo.page("payment", covers="[src]")
    repo.run("checked", "payment")
    repo.commit()
    (repo.root / "src/old.sql").unlink()
    repo.write("src/ใหม่.ts", "x\n")
    repo.write("src/added.ts", "y\n")
    repo.git("add", "src/added.ts")
    assert repo.run("check", "payment").stdout.splitlines()[1:8] == [
        "    src/added.ts (new)", "    +y", "    src/old.sql (deleted)", "    --- a comment", "    -select 1", "    src/ใหม่.ts (new)", "  The page says:"]


def test_a_long_change_is_a_command(repo):
    import wiki

    repo.write("src/pay.ts", FEE + "x\n" * wiki.SHOWN_CHANGES)
    assert repo.run("check", "payment").stdout.count("    +x\n") == wiki.SHOWN_CHANGES
    repo.write("src/pay.ts", FEE + "x\n" * (wiki.SHOWN_CHANGES + 1))
    start = repo.git("rev-parse", "--short", "HEAD").strip()
    assert repo.run("check", "payment").stdout.splitlines()[1:3] == [f"    {wiki.SHOWN_CHANGES + 1} lines changed: git diff {start} -- src/pay.ts", "  The page says:"]


def test_a_path_with_signs_of_the_shell_is_only_that_path(repo):
    """As in a Next.js project: src/app/[id] is a folder and no pattern."""
    import wiki

    repo.write("src/app/[id]/page.ts", FEE)
    repo.write("src/app/i/page.ts", FEE)
    repo.page("payment", covers="['src/app/[id]/page.ts']")
    repo.run("checked", "payment")
    start = repo.commit()
    repo.write("src/app/[id]/page.ts", "x\n")
    repo.write("src/app/i/page.ts", "y\n")
    assert "    src/app/[id]/page.ts\n    -export const fee = 1\n    +x\n  The page says:" in repo.run("check", "payment").stdout
    repo.write("src/app/[id]/page.ts", "x\n" * wiki.SHOWN_CHANGES)
    assert f"{wiki.SHOWN_CHANGES + 1} lines changed: git diff {start} -- 'src/app/[id]/page.ts'\n" in repo.run("check", "payment").stdout


def test_the_page_is_shown_as_it_is_written(repo):
    """An agent looks for the sentence in the page to correct it."""
    repo.page("payment", body="Before any heading\n## Rules\n- **Never** floats.\n1. First.\n\nA paragraph\nof two lines.\n")
    assert repo.run("check", "payment").stdout == "ok: 1 page\n"
    repo.write("src/pay.ts", "export const fee = 2\n")
    assert """
  The page says:
    No heading: Before any heading
    Rules: **Never** floats.
    Rules: 1. First.
    Rules: A paragraph
    of two lines.
Correct each""" in repo.run("check").stdout


def test_what_was_committed_is_only_named(repo):
    """After a merge there can be a dozen such pages, and the task of who asks is most likely another one."""
    repo.write("lib/stock.ts", "export const pieces = 6\n")
    repo.commit()
    result = repo.run("check")
    assert (result.stdout, result.returncode) == (COMMITTED, 1)
    repo.write("src/pay.ts", "export const fee = 2\n")
    text = repo.run("check").stdout
    assert text.startswith("recheck  wiki/payment.md") and "lib/stock.ts" not in text and text.endswith(COMMITTED + LEARNED.format("payment"))
    assert repo.run("checked", "payment").stdout == "checked: payment\n" + COMMITTED


def test_a_change_that_no_page_covers_asks_for_what_is_worth_keeping(repo):
    """No page is wrong then, so nothing else would bring the wiki to mind, and that part would never get its first page."""
    repo.write("lib/tax.ts", "export const tax = 7\n")
    result = repo.run("check")
    assert (result.stdout, result.returncode) == ("ok: 2 pages\n" + NEW_GROUND, 0)
    assert repo.run("check", "stock").stdout == "ok: 1 page\n"
    repo.commit()
    assert repo.run("check").stdout == "ok: 2 pages\n"


def test_it_stops_asking_when_something_was_written_down(repo):
    """The line can stand on a page about other files. The answer of the last `check` is then a clean one."""
    repo.write("lib/tax.ts", "export const tax = 7\n")
    repo.page("stock", covers="[lib/stock.ts]", summary="Stock", body="## Pitfalls\n- Reserve first.\n- No tax on what is only reserved.\n")
    result = repo.run("check")
    assert (result.stdout, result.returncode) == ("ok: 2 pages\n", 0)


def test_it_asks_that_also_while_the_pages_of_others_are_open(repo):
    repo.write("lib/stock.ts", "export const pieces = 6\n")
    repo.commit()
    repo.write("lib/tax.ts", "export const tax = 7\n")
    result = repo.run("check")
    assert (result.stdout, result.returncode) == (COMMITTED + NEW_GROUND, 1)


def test_it_asks_once_when_a_page_covers_one_of_the_changes(repo):
    """The page brings the question, and once it is compared the question has been answered."""
    repo.write("lib/tax.ts", "export const tax = 7\n")
    repo.write("src/pay.ts", "export const fee = 2\n")
    result = repo.run("check")
    assert result.stdout.count(ADD) == 1 and result.stdout.endswith(LEARNED.format("payment"))
    assert repo.run("checked", "payment").stdout == "checked: payment\nok: 2 pages\n"
    assert repo.run("check").stdout == "ok: 2 pages\n"


def test_words_for_agents_are_no_change_to_ask_about(repo):
    repo.write("AGENTS.md", "# Shop\n")
    repo.write("CLAUDE.md", "@AGENTS.md\n")
    assert repo.run("check").stdout == "ok: 2 pages\n"


def test_a_page_that_i_wrote_is_shown_also_when_its_file_did_not_change(repo):
    """No commit is behind it, so it is not the page of somebody else."""
    repo.write("lib/tax.ts", "export const tax = 7\n")
    repo.commit()
    repo.page("tax", covers="[lib/tax.ts]", summary="Taxes", body="## Rules\n- Never rounded.\n")
    assert repo.run("check").stdout == "recheck  wiki/tax.md  never checked\n  The page says:\n    Rules: Never rounded.\n" + LEARNED.format("tax")
    repo.run("checked", "tax")
    repo.commit()
    repo.page("tax", covers="[lib/tax.ts, src/pay.ts]", summary="Taxes", body="## Rules\n- Never rounded.\n")
    assert repo.run("check").stdout == "recheck  wiki/tax.md  src/pay.ts was never checked\n  The page says:\n    Rules: Never rounded.\n" + LEARNED.format("tax")


def test_a_page_that_somebody_committed_and_never_compared_is_only_named(repo):
    repo.page("payment", covers="[src/pay.ts, lib/stock.ts]", body="## Rules\n- Amounts are integers.\n")
    repo.commit()
    assert repo.run("check").stdout == COMMITTED.replace("stock", "payment")


def test_a_new_page_is_shown_also_in_a_wiki_that_git_does_not_see(repo):
    repo.git("rm", "-r", "-q", "--cached", "wiki")
    repo.write(".git/info/exclude", "/wiki/\n")
    repo.commit()
    repo.page("tax", covers="[lib/stock.ts]", summary="Taxes", body="## Rules\n- Never rounded.\n")
    assert repo.run("check").stdout == "recheck  wiki/tax.md  never checked\n  The page says:\n    Rules: Never rounded.\n" + LEARNED.format("tax")


def test_checked_only_names_the_pages_that_are_left(repo):
    """Whoever compares several pages one by one has seen the others in the answer of `check`."""
    repo.write("src/pay.ts", "export const fee = 2\n")
    repo.write("lib/stock.ts", "export const pieces = 6\n")
    assert repo.run("checked", "payment").stdout == "checked: payment\nrecheck  wiki/stock.md  lib/stock.ts changed\n"


def test_a_page_that_is_named_is_shown_also_when_the_change_is_committed(repo):
    repo.write("lib/stock.ts", "export const pieces = 6\n")
    repo.commit()
    result = repo.run("check", "stock")
    assert (result.stdout, result.returncode) == ("""\
recheck  wiki/stock.md  lib/stock.ts changed
    lib/stock.ts
    -export const pieces = 5
    +export const pieces = 6
  The page says:
    Pitfalls: Reserve first.
""" + LEARNED.format("stock"), 1)
    assert repo.run("check", "payment").stdout == "ok: 1 page\n"


def test_pages_beyond_the_limit_are_named(repo):
    import wiki

    fit = wiki.SHOWN_CHECKED // wiki.MAX_WORDS  # so many pages of nearly the greatest length
    names = [f"page-{number}" for number in range(fit + 1)] + ["short"]
    for name in names:
        repo.page(name, body="## Rules\n- " + "word " * (5 if name == "short" else wiki.MAX_WORDS - 20) + "\n")
    repo.run("checked", *names)
    repo.commit()
    repo.write("src/pay.ts", "export const fee = 2\n")
    result = repo.run("check")
    assert [line.split()[1] for line in lines(result)] == [f"wiki/{name}.md" for name in [*names[:-1], "payment", "short"]]
    assert result.stdout.count("The page says:") == fit
    assert result.stdout.endswith(f"Also changed, not shown here: `python3 wiki/wiki.py check page-{fit} payment short` shows them.\n"
                                  + LEARNED.format(" ".join(names[:fit])))


def test_one_page_is_shown_however_long_it_is(repo):
    import wiki

    repo.page("payment", body="## Rules\n- " + "word " * (wiki.SHOWN_CHECKED + 1) + "\n")
    repo.write("src/pay.ts", "export const fee = 2\n")
    assert repo.run("check").stdout.count("The page says:") == 1


UNKNOWN = "    What changed in src/pay.ts is not known: compare the page with it as it is now.\n  The page says:\n    Rules: Never floats.\n"


def test_without_git_the_page_is_shown_and_not_the_change(project):
    project.page("payment")
    project.run("checked", "payment")
    project.write("src/pay.ts", "export const fee = 2\n")
    assert project.run("check", "payment").stdout == "recheck  wiki/payment.md  src/pay.ts changed\n" + UNKNOWN + LEARNED.format("payment")
    assert "The page says:" in project.run("check").stdout


def test_the_change_is_not_known_when_no_commit_has_the_file_as_it_was_checked(project):
    project.page("payment")
    project.run("checked", "payment")
    project.write("src/pay.ts", "export const fee = 2\n")  # changed again before the first commit
    project.commit()
    project.write("src/pay.ts", "export const fee = 3\n")
    assert UNKNOWN in project.run("check", "payment").stdout


def test_a_page_that_was_never_checked_is_shown_whole(project):
    project.page("payment")
    project.commit()
    assert project.run("check", "payment").stdout == "recheck  wiki/payment.md  never checked\n  The page says:\n    Rules: Never floats.\n" + LEARNED.format("payment")


def test_it_works_in_a_folder_of_a_repository_and_whatever_the_settings_of_git_are(repo, tmp_path):
    (repo.root / ".git").rename(tmp_path / ".git")
    for key, value in (("diff.external", "false"), ("diff.mnemonicPrefix", "true"), ("color.ui", "always"), ("status.showUntrackedFiles", "no"),
                       ("status.relativePaths", "false")):
        repo.git("config", key, value, cwd=tmp_path)
    repo.git("add", "-A", cwd=tmp_path)
    repo.git("commit", "-q", "-m", "Into a folder", cwd=tmp_path)
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib/stock.ts").write_text("x\n")  # the same name as a covered file, and outside the project
    repo.write("src/pay.ts", "export const fee = 2\n")
    assert lines(repo.run("check")) == ["recheck  wiki/payment.md  src/pay.ts changed"]
    assert repo.run("check", "payment").stdout.startswith(
        "recheck  wiki/payment.md  src/pay.ts changed\n    src/pay.ts\n    -export const fee = 1\n    +export const fee = 2\n  The page says:\n")


@pytest.mark.parametrize("page, kind, advice", [
    ({"covers": "[src/none.ts]"}, "gone", "gone: find where it went and correct the header, or delete the page when its part is gone.\n"),
    ({"covers": None, "checked": "2020-01-01"}, "old", "old: look at the sources of the page again, then run `checked`.\n"),
    ({"body": "## Facts\n- [x](none.md)\n- `src/none.ts`\n"}, "link", "link: correct it. A file that is meant to be missing is written without backticks.\n"),
    ({"body": "## Facts\n- ghp_" + "a" * 36 + "\n"}, "secret", "secret: take it out, and tell the user which kind it is: when it was committed, only replacing it helps.\n"),
])
def test_it_says_once_what_to_do_about_each_kind_of_problem(project, page, kind, advice):
    project.page("payment", **page)
    project.page("other", **page)
    result = project.run("check")
    assert len(lines(result, kind)) >= 2 and result.stdout.count(advice) == 1


def test_whoever_may_only_read_can_check(repo):
    repo.page("payment", summary="Other words")  # so the index would have to be written
    (repo.root / "wiki/stock.md").unlink()  # and its record deleted
    index, folder = repo.root / "wiki/index.md", repo.root / "wiki/checked"
    index.chmod(0o444)
    folder.chmod(0o555)
    try:
        result = repo.run("check")
    finally:
        index.chmod(0o644)
        folder.chmod(0o755)
    assert (result.stdout, result.stderr, result.returncode) == ("ok: 1 page\n", "", 0)


# Two branches


def merge(repo, ours, theirs) -> subprocess.CompletedProcess:
    """Two branches that each did something and committed it, and then their merge by plain git: a web page that merges reads no
    .gitattributes."""
    repo.git("checkout", "-q", "-b", "other")
    theirs()
    repo.commit("Theirs")
    repo.git("checkout", "-q", "main")
    ours()
    repo.commit("Ours")
    return subprocess.run(["git", "merge", "-q", "--no-edit", "other"], cwd=repo.root, capture_output=True, text=True, env={**os.environ, **GIT})


def work(repo, path: str, text: str, *pages: str):
    """A change, and the comparison of the pages about it."""
    def do() -> None:
        repo.write(path, text)
        assert repo.run("checked", *pages).returncode == 0
    return do


@pytest.mark.parametrize("ours, theirs, doubts", [
    ("src/pay.ts", "lib/stock.ts", []),
    ("lib/a.ts", "lib/b.ts", ["recheck  wiki/all.md  lib changed"]),  # nobody compared the page with both changes
    ("lib/a.ts", "lib/a.ts", []),  # both made the same change
])
def test_branches_that_compared_the_same_pages_can_be_merged(repo, ours, theirs, doubts):
    long = [f"src/{'a-long-name-' * 9}{number}.ts" for number in range(3)]
    for path in (*long, "lib/a.ts", "lib/b.ts"):
        repo.write(path, "1\n")
    repo.page("all", covers=f"[src/pay.ts, lib, {', '.join(long)}]", summary="All of it")
    repo.page("stock", covers="[lib/stock.ts]", summary="Stock", body="## Pitfalls\n- Reserve first.\n")
    repo.run("checked", "all", "payment", "stock")
    repo.commit("Pages")
    merged = merge(repo, work(repo, ours, "2\n", "all", "payment", "stock"), work(repo, theirs, "2\n", "all", "payment", "stock"))
    assert (merged.stdout, merged.stderr, merged.returncode) == ("", "", 0)
    result = repo.run("check", "all", "payment", "stock")
    assert lines(result) == doubts


@pytest.mark.parametrize("attributes", [True, False])
def test_branches_that_changed_the_index_side_by_side_need_no_second_look(repo, attributes):
    """Git joins the index by itself when it reads the wiki's .gitattributes. When it stops at a conflict there, `check` solves it."""
    if attributes:
        repo.write("wiki/.gitattributes", "\n".join(setup.FOR_GIT) + "\n")
        repo.commit("Attributes")

    def ours() -> None:
        repo.page("payment", summary="Payments, dearer")
        work(repo, "src/pay.ts", "export const fee = 2\n", "payment")()

    def theirs() -> None:
        repo.page("stock", covers="[lib/stock.ts]", summary="Stock, counted anew", body="## Pitfalls\n- Reserve first.\n")
        work(repo, "lib/stock.ts", "export const pieces = 6\n", "stock")()

    assert (merge(repo, ours, theirs).returncode == 0) == attributes
    assert repo.git("diff", "--name-only", "--diff-filter=U").split() == ([] if attributes else ["wiki/index.md"])
    result = repo.run("check")
    assert (result.stdout, result.returncode) == ("ok: 2 pages\n", 0)
    assert (repo.root / "wiki/index.md").read_text(encoding="utf-8").splitlines()[-2:] == [
        "- [payment](payment.md): Payments, dearer", "- [stock](stock.md): Stock, counted anew"]
