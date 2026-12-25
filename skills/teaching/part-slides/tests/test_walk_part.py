"""walk_part.py on a made-up check page: the markup the template draws, without a browser."""

import html
import shutil

import pytest

import walk_part

pytestmark = pytest.mark.skipif(shutil.which("bash") is None or shutil.which("git") is None, reason="needs bash and git")


def code(text: str, lang: str = "bash") -> str:
    rows = "".join(f'<span class="rs-row" data-line="{i}"><span class="rs-ln">{i}</span><span class="rs-src"><span class="hljs-x">{html.escape(line)}</span></span></span>'
                   for i, line in enumerate(text.split("\n"), 1))
    return f'<figure class="rs-codeblock"><button>Copy</button><pre class="rs-code" data-lang="{lang}"><code>{rows}</code></pre></figure>'


def output(text: str, command: str | None = None, caption: str = "") -> str:
    head = f'<div class="rs-command"><code>{html.escape(command)}</code><button>Copy</button></div>' if command else ""
    return f'<figure class="rs-output">{head}{caption}<pre>{html.escape(text)}</pre></figure>'


def page(*slides: str) -> str:
    def frame(name: str) -> str:
        return f'<section data-frame="{name}">' + "".join(f'<div data-check-slide="1-{i:03d}"><section>{body}</section></div>' for i, body in enumerate(slides, 1)) + "</section>"
    return f'<div class="rs-check" data-done="true">{frame("desktop")}{frame("phone")}</div>'


def walk(*slides: str, **options):
    return walk_part.walk(walk_part.read_slides(page(*slides)), **options)


IDENTITY = "git config --global user.name Mia\ngit config --global user.email mia@example.invalid\ngit config --global init.defaultBranch main"


def test_a_part_whose_commands_follow_each_other_passes_with_other_hashes_and_dates():
    report, good = walk(
        code("mkdir shop && cd shop\ngit init -q\necho apple > list.txt"),
        code("git add list.txt\ngit commit -m 'add the list'") + output("[main (root-commit) 1a2b3c4] add the list\n 1 file changed, 1 insertion(+)\n create mode 100644 list.txt"),
        output("commit 1a2b3c4d5e6f708192a3b4c5d6e7f8091a2b3c4d (HEAD -> main)\nAuthor: Mia <mia@example.invalid>\nDate:   Mon Jan 5 10:00:00 2026 +0700\n\n    add the list", command="git log"),
        setup=IDENTITY,
    )
    assert good, report
    assert report == ["ok 1-001 (no output on the slide)", "ok 1-002", "ok 1-003"]


def test_a_missing_cd_or_edit_is_reported_on_the_slide_that_breaks():
    report, good = walk(code("mkdir shop\necho apple > shop/list.txt"), code("cat list.txt") + output("apple"))
    assert not good
    assert report[1] == "differs 1-002"
    assert any("-apple" in line for line in report) and any("No such file" in line for line in report)


def test_the_commands_see_a_terminal_so_an_output_recorded_through_a_pipe_differs():
    shown = code("[ -t 1 ] && echo terminal || echo pipe")
    assert walk(shown + output("terminal"))[1]
    assert not walk(shown + output("pipe"))[1]


def test_an_excerpt_of_the_output_passes_only_in_its_order():
    assert walk(code("seq 1 9") + output("2\n5\n9"))[1]
    assert not walk(code("seq 1 9") + output("5\n2"))[1]


def test_code_in_another_language_and_an_illustrative_output_are_not_compared():
    report, good = walk(code("print(1)", "python") + output("1"), code("echo a") + output("b", caption="<figcaption>example</figcaption>"))
    assert good and report == ["not run 1-001 (python)", "ok 1-002 (no output on the slide)"]


def test_a_skipped_slide_is_not_run_and_an_unknown_one_is_an_error():
    report, good = walk(code("mkdir a") + output(""), code("mkdir a") + output(""), skip={"1-002"})
    assert good and len(report) == 1
    with pytest.raises(walk_part.WalkError):
        walk(code("true"), skip={"1-099"})


def test_a_command_that_never_ends_is_stopped_and_the_slides_from_it_on_are_not_reached():
    report, good = walk(code("echo a") + output("a"), code("sleep 60") + output("x"), code("echo b") + output("b"), timeout=1.5)
    assert not good
    assert [line.split(":")[0] for line in report] == ["ok 1-001", "not reached 1-002", "not reached 1-003"]


def test_it_runs_in_a_temporary_home_with_no_remote_but_a_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    report, good = walk(code("pwd") + output("~"), code("touch made-here"), code("git ls-remote git@host.invalid:a/b.git") + output("fatal: transport 'ssh' not allowed"))
    assert good, report
    assert list(tmp_path.iterdir()) == []


def test_main_reads_a_saved_page_and_refuses_an_unfinished_one(tmp_path, capsys):
    saved = tmp_path / "check.html"
    saved.write_text(page(code("$ echo a") + output("a")), encoding="utf-8")
    assert walk_part.main(["--html", str(saved)]) == 0
    assert capsys.readouterr().out == "ok 1-001\n"
    saved.write_text("<div class='rs-check' data-done='false'></div>", encoding="utf-8")
    assert walk_part.main(["--html", str(saved)]) == 2
    assert "finished check page" in capsys.readouterr().err
