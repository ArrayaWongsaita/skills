import importlib.util
import os

import pytest

from conftest import SKILL_DIR, heads, lines


def header(line: str = "covers: [src/pay.ts]", summary: str | None = "Payments") -> str:
    first = [] if summary is None else [f"summary: {summary}"]
    return "\n".join(["---", *first, line, "---", ""])


TOO_LONG = "at most 600: move one subject, with all its reasons, to a page of its own"
FORMAT = [
    ("## Rules\n- x\n", "no header"),
    ("---\nsummary: Payments\n## Rules\n- x\n", "no header"),  # it never ends
    ("", "no header"),
    (header("cover: [src/pay.ts]"), 'unknown field "cover"'),
    (header("<<<<<<< HEAD"), 'cannot read the header line "<<<<<<< HEAD"'),
    (header("covers: [src/pay.ts]", summary=None), "no summary"),
    (header("covers: [src/pay.ts]", summary=""), "no summary"),
    (header("covers: [src/pay.ts]", summary="s" * 121), "summary is 121 characters, at most 120"),
    (header("covers: [../pay.ts]"), 'covers "../pay.ts" is outside the project'),
    (header("covers: [src/../../pay.ts]"), 'covers "src/../../pay.ts" is outside the project'),
    (header("covers: [/etc/hosts]"), 'covers "/etc/hosts" is outside the project'),
    (header("covers: [.]"), 'covers "." is the whole project: name the files'),
    (header("covers: [wiki/refund.md]"), 'covers "wiki/refund.md" is the wiki itself'),
    (header("covers: [src/pay.ts]\ncovers: [src/refund.ts]"), 'field "covers" is there twice'),
    (header("about: [../docs]"), 'about "../docs" is outside the project'),
    (header("about: [wiki]"), 'about "wiki" is the wiki itself'),
    (header("about: [.]"), 'about "." is the whole project: name the files'),
    (header('about: ["**"]'), 'about "**" is the whole project: name the files'),
    (header('about: ["**/*"]'), 'about "**/*" is the whole project: name the files'),
    (header("checked: yesterday"), 'checked "yesterday" is not a date'),
    (header("checked: 2026-13-01"), 'checked "2026-13-01" is not a date'),
    (header() + "no heading here\n", "no heading"),
    (header() + "## Status\n- x\n", 'heading "Status" is not one of Rules, Decisions, Pitfalls, Facts'),
    (header() + "# Payment\n", 'heading "Payment" is not one of Rules, Decisions, Pitfalls, Facts'),
    (header() + "## Rules\n" + "word " * 600, f"601 words, {TOO_LONG}"),
    (header() + "## Rules\n" + "ก" * 3000, f"601 words, {TOO_LONG}"),
    (header() + "## Rules\n" + "ที่นี่ " * 600, f"721 words, {TOO_LONG}"),  # vowels and tone marks are letters too
]


@pytest.mark.parametrize("text, detail", FORMAT, ids=[f"{number}-{detail[:30]}" for number, (_, detail) in enumerate(FORMAT)])
def test_a_page_in_the_wrong_form_is_named_with_the_reason(project, text, detail):
    project.write("wiki/payment.md", text)
    result = project.run("check")
    assert f"format  wiki/payment.md  {detail}" in result.stdout.splitlines()
    assert result.returncode == 1


@pytest.mark.parametrize("text", [
    header() + "## Rules\n- x\n## Decisions\n- x\n## Pitfalls\n- x\n## Facts\n- x\n",
    header("covers: [src/pay.ts]", summary="s" * 120) + "## Rules\n- x\n",
    header("checked: 2026-12-26") + "## Facts\n- x\n",
    header() + "## Rules\n" + "word " * 599,
    header() + "## Rules\n" + "ก" * 2995,
    header().replace("\n", "\r\n") + "## Rules\r\n- x\r\n",
    "\ufeff" + header() + "## Rules\n- x\n",
    header() + "## Rules  \n- x\n## Facts ##\n- x\n",
], ids=["every heading", "summary of 120", "no covers", "600 words", "600 words of Thai", "CRLF", "byte order mark", "loose headings"])
def test_a_page_in_the_right_form_is_not_named(project, text):
    project.write("wiki/payment.md", text)
    assert lines(project.run("check"), "format") == []


def test_a_page_that_is_not_text_is_named_and_does_not_stop_the_check(project):
    (project.root / "wiki" / "payment.md").write_bytes(b"---\nsummary: \xff\n---\n")
    project.write("wiki/refund.md", "")
    assert lines(project.run("check"), "format") == ["format  wiki/payment.md  is not UTF-8 text", "format  wiki/refund.md  no header"]


@pytest.mark.parametrize("name", ["Payment Notes", "payment_notes", "payment-", "การเงิน"])
def test_a_name_that_is_not_kebab_case_is_named(project, name):
    project.page(name)
    assert f"format  wiki/{name}.md  name pages like payment-notes.md" in project.run("check").stdout.splitlines()


def test_a_page_in_a_subfolder_is_named(project):
    project.page("decisions/x")
    assert "format  wiki/decisions/x.md  pages sit directly in wiki/" in project.run("check").stdout.splitlines()


@pytest.mark.parametrize("covers, files", [
    ("[a.ts, b.ts]", " (`a.ts`, `b.ts`)"),
    ("""["a.ts", 'b.ts']""", " (`a.ts`, `b.ts`)"),
    ("[\n  a.ts,\n  b.ts,\n]", " (`a.ts`, `b.ts`)"),
    ("\n  [\n    a.ts,\n    b.ts,\n  ]", " (`a.ts`, `b.ts`)"),  # as Prettier breaks a long one
    ("\n- a.ts\n- b.ts", " (`a.ts`, `b.ts`)"),
    ("\n  - a.ts\n  - b.ts", " (`a.ts`, `b.ts`)"),
    ("a.ts", " (`a.ts`)"),
    ("[./src/, app/[id]]", " (`src`, `app/[id]`)"),
    ("[]", ""),
])
def test_covers_can_be_written_as_a_list_in_brackets_or_as_dash_lines(project, covers, files):
    project.page("payment", covers=covers)
    assert project.run("index").returncode == 0
    assert (project.root / "wiki/index.md").read_text(encoding="utf-8").splitlines()[-1] == f"- [payment](payment.md): Payments{files}"


def test_a_comment_in_a_code_block_is_not_a_heading(project):
    project.page("payment", body="## Facts\n```bash\n# npm ci\n```\n- x\n\n  ~~~~\n  # one\n  ~~~\n  # two\n  ~~~~\n```\n```js\n# three\n```\n")
    assert lines(project.run("check"), "format") == []


def test_a_heading_after_a_code_block_is_still_checked(project):
    project.page("payment", body="## Facts\n```bash\nnpm ci\n```\n## Status\n")
    assert len(lines(project.run("check"), "format")) == 1


def test_a_broken_relative_link_is_named(project):
    project.page("payment", body="## Facts\n- [ADR](../docs/adr/0012.md) and [refund](refund.md#rules \"see\")\n- [again](refund.md)\n"
                                 "- [page](../app/(auth)/page.tsx)\n")
    assert lines(project.run("check"), "link") == ["link  wiki/payment.md  ../docs/adr/0012.md is not there",
                                                   "link  wiki/payment.md  refund.md is not there",
                                                   "link  wiki/payment.md  ../app/(auth)/page.tsx is not there"]


def test_a_link_that_works_or_is_not_a_relative_path_is_not_named(project):
    project.write("docs/adr/0012.md", "x")
    project.write("docs/two words.md", "x")
    project.write("app/(auth)/page.tsx", "x")
    project.page("payment", body="## Facts\n- [ADR](../docs/adr/0012.md#why) [two](<../docs/two words.md>) [three](../docs/two%20words.md)\n"
                                 "- [page](../app/(auth)/page.tsx) [site](https://example.com/x) [mail](mailto:a@example.com) [part](#part)\n"
                                 "- `a[0](b)` and ``c[0](`d`)``\n```js\ne[0](f)\n```\n")
    assert lines(project.run("check"), "link") == []


@pytest.mark.parametrize("text, path", [
    ("`src/gone.ts`", "src/gone.ts"), ("``src/gone.ts``", "src/gone.ts"), ("` ./src/deep/gone.ts `", "src/deep/gone.ts"),
    ("`src/app/(auth)/[id]/page.tsx`", "src/app/(auth)/[id]/page.tsx"), ("`src/.env.example`", "src/.env.example"),
])
def test_a_file_that_the_text_names_and_that_is_not_there_is_named_once(project, text, path):
    project.page("payment", body=f"## Facts\n- See {text}, and again {text}.\n")
    assert lines(project.run("check"), "link") == [
        f"link  wiki/payment.md  {path} is not there (is it meant to be missing? then write it without backticks)"]


@pytest.mark.parametrize("text", [
    "`src/pay.ts`", "src/gone.ts", "```\n`src/gone.ts`\n```", "`src/*.gone.ts`", "`src/<name>.ts`", "`src/{a,b}.ts`", "`src/gone.ts:12`",
    "`node src/gone.js`", "`src/gone`", "`src/gone/`", "`/src/gone.ts`", "`../src/gone.ts`", "`application/x.json`", "`gone.ts`",
    "`src/made/client.ts`", "`src/run.log`", "`src/deep/made.ts`", "`src/node_modules/x/gone.js`",
])
def test_what_is_there_or_is_no_file_of_the_project_is_not_named(project, text):
    project.write(".gitignore", "/src/made/\n*.log\n")  # a build makes these, so a fresh clone does not have them
    project.write("src/deep/.gitignore", "made.ts\n")
    project.page("payment", body=f"## Facts\n- {text}\n" if "\n" not in text else f"## Facts\n{text}\n")
    assert lines(project.run("check"), "link") == []


def test_checked_does_not_mind_a_file_that_is_not_there(project):
    project.page("payment", body="## Decisions\n- Dropped: `src/queue.ts`.\n")
    assert project.run("checked", "payment").returncode == 0


def test_a_secret_is_named_by_its_kind_and_never_printed(project):
    token = "ghp_" + "a" * 36
    project.page("payment", body=f"## Facts\n```\n{token}\n```\n{token}\n")
    result = project.run("check")
    assert lines(result, "secret") == ["secret  wiki/payment.md  github-token"]
    assert token not in result.stdout + result.stderr


def test_a_secret_in_the_header_is_named_too(project):
    project.page("payment", summary="Payments, key AKIA" + "A" * 16)
    assert lines(project.run("check"), "secret") == ["secret  wiki/payment.md  aws-access-key-id"]


KEY = "AKIA" + "A" * 16
PEM = "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkq\n-----END PRIVATE KEY-----"


@pytest.mark.parametrize("text", [
    f"---\nsummary: Payments {KEY}\ncovers: [src/pay.ts]\n---\n## Rules\n- x\n",
    f"---\nsummary: Payments\n{KEY}\n---\n## Rules\n- x\n",
    f"---\nsummary: Payments\n{PEM}\n---\n## Rules\n- x\n",
    f"---\nsummary: Payments\ncovers: [src/{KEY}.ts]\nchecked: {KEY}\n---\n## Rules\n- x\n",
    f"---\nsummary: Payments\n---\n## {KEY}\n- [x](https/{KEY})\n",
])
def test_no_command_prints_or_copies_a_secret(project, text):
    project.write("wiki/payment.md", text)
    results = [project.run(*args) for args in (["check"], ["index"], ["for", "payments", "src/pay.ts"], ["checked", "payment"])]
    shown = "".join(result.stdout + result.stderr for result in results) + (project.root / "wiki/index.md").read_text(encoding="utf-8")
    assert KEY not in shown and "MIIEvQ" not in shown
    assert len(lines(results[0], "secret")) == 1
    assert (project.root / "wiki/payment.md").read_text(encoding="utf-8") == text


def unreadable(project, kind: str) -> None:
    path = project.root / "wiki/broken.md"
    if kind == "link":
        path.symlink_to("nowhere.md")
    elif kind == "folder":
        path.mkdir()
    else:
        path.write_text("x")
        path.chmod(0)


@pytest.mark.parametrize("kind", ["link", "folder", pytest.param("closed", marks=pytest.mark.skipif(os.geteuid() == 0, reason="root may read everything"))])
def test_a_page_that_cannot_be_read_is_named_and_stops_nothing_else(project, kind):
    project.page("payment")
    unreadable(project, kind)
    assert project.run("checked", "payment").stdout == "ok: 1 page\n"
    assert heads(project.run("for", "src/pay.ts")) == ["wiki/payment.md"]
    result = project.run("check")
    assert (lines(result, "format"), result.returncode, result.stderr) == (["format  wiki/broken.md  cannot be read"], 1, "")
    assert project.run("checked", "broken").returncode == 1


def test_an_index_that_is_not_utf_8_is_written_again(project):
    project.page("payment")
    project.run("checked", "payment")
    (project.root / "wiki/index.md").write_bytes(b"caf\xe9\n")
    assert len(lines(project.run("check"), "index")) == 1
    project.run("index")
    assert project.run("check").stdout == "ok: 1 page\n"


def test_what_the_system_refuses_is_said_without_a_traceback(project):
    project.page("payment")
    (project.root / "wiki/index.md").mkdir()
    for command in (["index"], ["checked", "payment"]):
        result = project.run(*command)
        assert (result.returncode, "index.md" in result.stderr, "Traceback" in result.stderr) == (1, True, False)


def test_a_key_is_named_once_by_its_most_exact_kind(project):
    project.page("payment", body="## Facts\n- sk-ant-" + "a" * 24 + "\n")
    assert lines(project.run("check"), "secret") == ["secret  wiki/payment.md  anthropic-key"]


def test_the_secret_patterns_are_those_of_report_skill_issue():
    import wiki

    path = SKILL_DIR.parent / "report-skill-issue" / "scripts" / "secrets_scan.py"
    spec = importlib.util.spec_from_file_location("secrets_scan", path)
    secrets_scan = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(secrets_scan)
    assert wiki.TOKEN_PATTERNS == secrets_scan.TOKEN_PATTERNS


INDEX = """# Project wiki

One line per page, written by `wiki.py`. Do not edit this file.

- [hosting](hosting.md): Where it runs
- [payment](payment.md): Cards | QR (`src/pay.ts`)
"""


def test_index_writes_one_line_per_page(project):
    project.page("payment", summary="Cards\n  | QR", about="[src]")  # the index names only what a page covers
    project.page("hosting", covers=None, summary="Where it runs")
    assert project.run("index").returncode == 0
    assert (project.root / "wiki/index.md").read_bytes().decode() == INDEX
    assert lines(project.run("check"), "index") == []


def test_check_says_when_the_index_does_not_match_the_pages(project):
    message = "index  wiki/index.md  does not match the pages: run python3 wiki/wiki.py index"
    project.page("payment")
    assert lines(project.run("check"), "index") == [message]
    project.run("index")
    project.page("payment", summary="Payments and refunds")
    assert lines(project.run("check"), "index") == [message]


def test_a_formatter_may_break_the_lines_of_the_index(project):
    project.page("payment", summary="Payments and refunds")
    project.run("index")
    index = project.root / "wiki/index.md"
    index.write_text(index.read_text(encoding="utf-8").replace("Payments and", "Payments\n  and") + "\n", encoding="utf-8")
    assert lines(project.run("check"), "index") == []


def test_the_index_is_wrong_when_its_last_page_is_gone(project):
    page = project.page("payment")
    project.run("index")
    page.unlink()
    assert len(lines(project.run("check"), "index")) == 1


def test_files_of_an_editor_in_a_hidden_folder_are_not_pages(project):
    project.write("wiki/.obsidian/plugins/x/README.md", "x")
    assert project.run("check").stdout == "ok: 0 pages\n"


def test_a_wiki_without_pages_has_no_problem(project):
    result = project.run("check")
    assert (result.stdout, result.returncode) == ("ok: 0 pages\n", 0)


def test_the_messages_name_the_folder_the_wiki_is_in(project):
    project.page("payment")
    (project.root / "wiki").rename(project.root / "agent-wiki")
    result = project.run("check", script="agent-wiki/wiki.py")
    assert lines(result, "index") == ["index  agent-wiki/index.md  does not match the pages: run python3 agent-wiki/wiki.py index"]
