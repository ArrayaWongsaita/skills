"""`check` in a project with git."""
import os
import subprocess

import pytest

from conftest import GIT, lines


@pytest.fixture
def repo(project):
    """Two pages about two files, compared and committed."""
    project.write("lib/stock.ts", "export const pieces = 5\n")
    project.page("payment", body="## Rules\n- Amounts are integers.\n## Facts\n- The bank closes\n  at 22:00.\n")
    project.page("stock", covers="[lib/stock.ts]", summary="Stock", body="## Pitfalls\n- Reserve first.\n")
    project.run("checked", "payment", "stock")
    project.commit()
    return project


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
