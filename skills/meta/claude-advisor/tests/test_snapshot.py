import os
import subprocess

import pytest

import snapshot

ID = ["-c", "user.name=t", "-c", "user.email=t@example.com"]


def git(folder, *args):
    return subprocess.run(["git", *ID, *args], cwd=folder, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def repo(tmp_path):
    folder = tmp_path / "repo"
    folder.mkdir()
    git(folder, "init", "-q")
    (folder / "a.ts").write_text("one\n")
    git(folder, "add", "-A")
    git(folder, "commit", "-qm", "base")
    return folder


def test_sees_committed_uncommitted_and_new_files(repo):
    start = snapshot.start_tree(repo)
    (repo / "a.ts").write_text("two\n")
    git(repo, "commit", "-qam", "part 1")
    (repo / "b.ts").write_text("new\n")
    now = snapshot.take(repo)
    assert snapshot.changed(repo, start, now) == ["a.ts", "b.ts"]
    assert snapshot.line_count(repo, start, now) == 3
    text = snapshot.diff(repo, start, now, 60_000)
    assert "-one" in text and "+two" in text and "+new" in text


def test_two_snapshots_show_only_what_came_between(repo):
    (repo / "a.ts").write_text("two\n")
    first = snapshot.take(repo)
    (repo / "b.ts").write_text("new\n")
    assert snapshot.changed(repo, first, snapshot.take(repo)) == ["b.ts"]


def test_an_edit_in_the_same_moment_as_the_last_git_add_is_seen(repo):
    # git trusts size and time, except for files as new as the index: a copied index must keep its time.
    git(repo, "config", "core.trustctime", "false")
    moment = (1_700_000_000, 1_700_000_000)
    os.utime(repo / "a.ts", moment)
    git(repo, "add", "-A")
    git(repo, "update-index", "--refresh")
    os.utime(repo / ".git" / "index", moment)
    start = snapshot.start_tree(repo)
    (repo / "a.ts").write_text("two\n")
    os.utime(repo / "a.ts", moment)
    assert snapshot.changed(repo, start, snapshot.take(repo)) == ["a.ts"]


def test_secret_files_are_in_neither_diff_nor_snapshot(repo):
    (repo / ".env").write_text("K=MARKER\n")
    git(repo, "add", "-f", ".env")
    git(repo, "commit", "-qm", "tracked secret")
    start = snapshot.start_tree(repo)
    (repo / "api").mkdir()
    for name in (".env", "api/.env.local", "a.pem", "api/b.key"):
        (repo / name).write_text("K=MARKER2\n")
    now = snapshot.take(repo)
    assert snapshot.changed(repo, start, now) == []
    assert "MARKER" not in snapshot.diff(repo, start, now, 60_000)
    assert subprocess.run(["git", "grep", "-q", "MARKER", now], cwd=repo).returncode == 1


def test_staging_area_is_unchanged(repo):
    (repo / "staged.ts").write_text("s\n")
    git(repo, "add", "staged.ts")
    (repo / "loose.ts").write_text("l\n")
    index = (repo / ".git" / "index").read_bytes()
    snapshot.take(repo)
    assert (repo / ".git" / "index").read_bytes() == index
    assert git(repo, "status", "--porcelain") == "A  staged.ts\n?? loose.ts\n"


def test_repository_without_a_commit(tmp_path):
    git(tmp_path, "init", "-q")
    (tmp_path / "a.ts").write_text("one\n")
    start, now = snapshot.start_tree(tmp_path), snapshot.take(tmp_path)
    assert "+one" in snapshot.diff(tmp_path, start, now, 60_000)


def test_from_a_subfolder_the_whole_repository_is_seen(repo):
    (repo / "app").mkdir()
    assert snapshot.top_folder(repo / "app").resolve() == repo.resolve()


def test_names_with_spaces_and_thai_letters(repo):
    (repo / "บันทึก งาน.md").write_text("x\n")
    start, now = snapshot.start_tree(repo), snapshot.take(repo)
    assert snapshot.changed(repo, start, now) == ["บันทึก งาน.md"]
    assert "บันทึก งาน.md" in snapshot.diff(repo, start, now, 60_000)


def test_big_and_lock_files_are_named_and_a_later_small_one_is_shown(repo):
    (repo / "big.ts").write_text("BIG\n" * 5000)
    (repo / "pnpm-lock.yaml").write_text("LOCK\n")
    (repo / "small.ts").write_text("SMALL\n")
    text = snapshot.diff(repo, snapshot.start_tree(repo), snapshot.take(repo), 5000)
    assert "BIG" not in text and "LOCK" not in text and "+SMALL" in text
    assert "Not shown: big.ts, pnpm-lock.yaml" in text


def test_binary_and_non_utf8_files_do_not_break_it(repo):
    (repo / "i.bin").write_bytes(b"\0\xff\xfe")
    (repo / "l.txt").write_bytes(b"caf\xe9\n")
    start, now = snapshot.start_tree(repo), snapshot.take(repo)
    assert snapshot.line_count(repo, start, now) == 2
    assert "l.txt" in snapshot.diff(repo, start, now, 60_000)


def test_no_git_gives_none(tmp_path):
    assert snapshot.top_folder(tmp_path) is None
