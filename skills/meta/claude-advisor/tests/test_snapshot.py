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


def test_a_file_replaced_by_a_link_is_shown(repo):
    start = snapshot.start_tree(repo)
    (repo / "a.ts").unlink()
    (repo / "a.ts").symlink_to("b.ts")
    (repo / "z.ts").write_text("LAST\n")
    text = snapshot.diff(repo, start, snapshot.take(repo), 60_000)
    assert "-one" in text and "+b.ts" in text and "+LAST" in text


def test_a_line_ending_rule_does_not_hide_the_work(repo):
    git(repo, "config", "core.autocrlf", "input")
    git(repo, "config", "core.safecrlf", "true")
    (repo / "w.ts").write_bytes(b"x\r\n")
    (repo / "z.ts").write_text("z\n")
    assert snapshot.changed(repo, snapshot.start_tree(repo), snapshot.take(repo)) == ["w.ts", "z.ts"]


def test_work_that_git_cannot_save_is_an_error_not_an_empty_diff(repo):
    git(repo, "config", "filter.gone.clean", "no-such-program")
    git(repo, "config", "filter.gone.required", "true")
    (repo / ".gitattributes").write_text("*.big filter=gone\n")
    (repo / "x.big").write_text("x\n")
    with pytest.raises(snapshot.SnapshotError, match="x.big"):
        snapshot.take(repo)


def test_an_unreadable_file_is_named_and_the_rest_is_saved(repo):
    (repo / "closed.ts").write_text("c\n")
    (repo / "closed.ts").chmod(0)
    (repo / "z.ts").write_text("z\n")
    unread = []
    now = snapshot.take(repo, unread)
    assert unread == ["closed.ts"] and snapshot.changed(repo, snapshot.start_tree(repo), now) == ["z.ts"]


@pytest.mark.parametrize("committed", [True, False])
def test_a_nested_repository_is_found_and_hides_nothing_else(repo, committed):
    (repo / "app").mkdir()
    git(repo / "app", "init", "-q")
    (repo / "app" / "in.ts").write_text("i\n")
    if committed:
        git(repo / "app", "add", "-A")
        git(repo / "app", "commit", "-qm", "x")
    (repo / "z.ts").write_text("z\n")
    assert snapshot.changed(repo, snapshot.start_tree(repo), snapshot.take(repo)) == ["z.ts"]
    assert snapshot.nested(repo) == ["app"]


def test_a_clean_submodule_is_not_reported(repo, tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    git(other, "init", "-q")
    (other / "o.ts").write_text("o\n")
    git(other, "add", "-A")
    git(other, "commit", "-qm", "x")
    git(repo, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(other), "lib")
    git(repo, "commit", "-qm", "sub")
    assert snapshot.nested(repo) == []
    (repo / "lib" / "o.ts").write_text("changed\n")
    assert snapshot.nested(repo) == ["lib"]


def test_a_submodule_setting_does_not_break_the_diff(repo, tmp_path):
    test_a_clean_submodule_is_not_reported(repo, tmp_path)
    git(repo, "config", "diff.submodule", "log")
    start = snapshot.start_tree(repo)
    git(repo / "lib", "commit", "-qam", "more")
    assert "Subproject commit" in snapshot.diff(repo, start, snapshot.take(repo), 60_000)


def test_a_lost_snapshot_is_noticed(repo):
    assert snapshot.exists(repo, snapshot.start_tree(repo)) is True
    assert snapshot.exists(repo, "0" * 40) is False


def test_a_long_list_of_names_is_cut():
    names = [f"node_modules/p{i}/index.js" for i in range(20_000)]
    text = snapshot.name_list(["a.ts", *names])
    assert text.startswith("a.ts, ") and len(text) < 2_500 and "more" in text and "node_modules" in text
    assert snapshot.name_list(["a", "b"]) == "a, b"
