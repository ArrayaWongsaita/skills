# flake8: noqa
# fmt: off
# type: ignore
"""Written by the project-wiki skill. Do not edit this copy: the skill replaces it on update.

The wiki keeps what the code cannot tell you, one page per part of the project. This script knows which page is about
which files, and which of those files changed after the page was last compared with them.

    python3 wiki/wiki.py for <path>...       the pages about these files or folders
    python3 wiki/wiki.py check [page]...     every problem, one per line
    python3 wiki/wiki.py checked <page>...   after you compared the page with the code: records that it is true now
    python3 wiki/wiki.py index               writes index.md again

Problems:
    recheck  a covered file changed, or the page was never checked: compare the two, fix the page, then run `checked`
    gone     a covered file is not there: correct `covers`, or delete the page
    old      a page without `covers` was checked more than 90 days ago: look at its sources again, then run `checked`
    link     a relative link leads nowhere
    format   the script cannot read the page, or it is too long
    index    index.md does not match the pages: run `index`
    secret   the page holds a key or a token: take it out, and tell the user, who has to replace it
Exit codes: 0 nothing to do, 1 something to look at, 2 wrong use.
"""
from __future__ import annotations

import hashlib
import json
import os
import posixpath
import re
import sys
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import unquote

HEADINGS = ("Rules", "Decisions", "Pitfalls", "Facts")
FIELDS = ("summary", "covers", "checked")
MAX_WORDS = 400
MAX_SUMMARY = 120
MAX_AGE_DAYS = 90  # for a page without `covers`
INDEX = "index.md"
RECORDS = "checked.json"  # {page: {covered path: fingerprint}}
GENERATED = ("node_modules", "dist", "build", "out", "target", "coverage", "venv", "__pycache__")  # left out of a covered folder

# The token shapes of the report-skill-issue skill: a match is a secret, whatever is around it.
_START = r"(?<![A-Za-z0-9])"
TOKEN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("anthropic-key", re.compile(_START + r"sk-ant-[A-Za-z0-9_-]{20,}")),
    ("openai-key", re.compile(_START + r"sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{20,}")),
    ("github-token", re.compile(_START + r"(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,})")),
    ("aws-access-key-id", re.compile(_START + r"(?:AKIA|ASIA)[0-9A-Z]{16}(?![0-9A-Z])")),
    ("google-api-key", re.compile(_START + r"AIza[0-9A-Za-z_-]{35}")),
    ("slack-token", re.compile(_START + r"xox[abprs]-[A-Za-z0-9-]{10,}")),
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:.*?-----END [A-Z ]*PRIVATE KEY-----"
                               r"|.*?(?=\n[ \t]*\n|\n[ \t]*```|\Z))", re.S)),
    ("jwt", re.compile(r"(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
)

HEADER = re.compile(r"---[ \t]*\n(.*?)^---[ \t]*(?:\n|\Z)", re.S | re.M)
HEADING = re.compile(r"^ {0,3}#{1,6}[ \t]+(.*?)[ \t]*#*[ \t]*$", re.M)
PAGE_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)")
LINK = re.compile(r"\]\(\s*(?:<([^<>\n]+)>|((?:[^()\s]|\([^()\s]*\))+))")  # one level of () inside, as in app/(auth)/page.tsx
THAI = re.compile(r"[\u0E00-\u0E7F]")


class WrongUse(Exception):
    pass


@dataclass
class Page:
    name: str  # its path in the wiki, without .md
    path: Path
    summary: str = ""
    covers: list[str] = field(default_factory=list)  # files and folders, relative to the project
    checked: str = ""
    body: str = ""
    problems: list[str] = field(default_factory=list)  # what is wrong with its form


def word_count(text: str) -> int:
    """Pieces between spaces that hold a letter or digit. Thai puts no spaces between words: five letters are one word."""
    pieces = THAI.sub(" ", text).split()
    return sum(1 for piece in pieces if re.search(r"[^\W_]", piece)) + len(THAI.findall(text)) // 5


def without_code_blocks(text: str) -> str:
    fence, kept = "", []
    for line in text.split("\n"):
        mark = re.match(r"\s*(`{3,}|~{3,})(.*)", line)
        if fence:
            if mark and mark.group(1).startswith(fence) and not mark.group(2).strip():
                fence = ""
        elif mark:
            fence = mark.group(1)
        else:
            kept.append(line)
    return "\n".join(kept)


def _plain(value: str) -> str:
    """A value on one line, without the quotes around it."""
    value = " ".join(value.split())
    return value[1:-1] if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'" else value


def _items(value: str) -> list[str]:
    """A list in brackets, as dash lines, or one bare value."""
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1]
    items = (_plain(re.sub(r"^\s*-\s+", "", item)) for item in re.split(r"[,\n]", value))
    return [item for item in items if item]


def _date(text: str) -> date | None:
    try:
        return date.fromisoformat(text) if re.fullmatch(r"\d{4}-\d\d-\d\d", text) else None
    except ValueError:
        return None


def _read_header(page: Page, text: str) -> None:
    fields: dict[str, str] = {}
    key = ""
    for line in text.split("\n"):
        start = re.match(r"([A-Za-z_-]+):(.*)", line)
        if start:
            key = start.group(1)
            if key in fields:
                page.problems.append(f'field "{key}" is there twice')
            fields[key] = start.group(2)
        elif key and line[:1] in ("", " ", "\t", "-", "]"):  # the value goes on
            fields[key] += "\n" + line
        else:
            page.problems.append(f'cannot read the header line "{line}"')
    page.problems += [f'unknown field "{name}"' for name in fields if name not in FIELDS]
    page.summary = _plain(fields.get("summary", ""))
    if not page.summary:
        page.problems.append("no summary")
    elif len(page.summary) > MAX_SUMMARY:
        page.problems.append(f"summary is {len(page.summary)} characters, at most {MAX_SUMMARY}")
    for item in _items(fields.get("covers", "")):
        covered = posixpath.normpath(item)
        if covered.startswith("/") or covered.split("/")[0] == "..":
            page.problems.append(f'covers "{item}" is outside the project')
        elif covered == ".":
            page.problems.append(f'covers "{item}" is the whole project: name the files')
        elif covered.split("/")[0] == page.path.parent.name:
            page.problems.append(f'covers "{item}" is the wiki itself')
        else:
            page.covers.append(covered)
    page.checked = _plain(fields.get("checked", ""))
    if page.checked and not _date(page.checked):
        page.problems.append(f'checked "{page.checked}" is not a date')


def _read_body(page: Page) -> None:
    headings = HEADING.findall(without_code_blocks(page.body))
    page.problems += [f'heading "{text}" is not one of {", ".join(HEADINGS)}' for text in headings if text not in HEADINGS]
    if not headings:
        page.problems.append("no heading")
    words = word_count(page.body)
    if words > MAX_WORDS:
        page.problems.append(f"{words} words, at most {MAX_WORDS}: split the page")


def read_page(path: Path) -> Page:
    page = Page(path.stem, path)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        page.problems.append("is not UTF-8 text")
        return page
    header = HEADER.match(text)
    if header:
        page.body = text[header.end():]
        _read_header(page, header.group(1).rstrip("\n"))
        _read_body(page)
    else:
        page.body = text
        page.problems.append("no header")
    return page


def pages(wiki: Path) -> list[Page]:
    """Every page, and also Markdown files that are in the wrong place."""
    found = []
    for path in sorted(wiki.rglob("*.md")):
        inner = path.relative_to(wiki)
        if inner.as_posix() == INDEX or any(part.startswith(".") for part in inner.parts):
            continue
        page = read_page(path)
        page.name = inner.with_suffix("").as_posix()
        if len(inner.parts) > 1:
            page.problems.append(f"pages sit directly in {wiki.name}/")
        elif not PAGE_NAME.fullmatch(page.name):
            page.problems.append("name pages like payment-notes.md")
        found.append(page)
    return found


def broken_links(page: Page) -> list[str]:
    text = CODE_SPAN.sub("", without_code_blocks(page.body))
    targets = (unquote((angled or bare).split("#")[0]) for angled, bare in LINK.findall(text))
    return [target for target in dict.fromkeys(targets)
            if not re.match(r"[A-Za-z][A-Za-z0-9+.-]*:", target) and not os.path.exists(page.path.parent / target)]


def secrets(page: Page) -> list[str]:
    """The kinds of secret in the file, never the secret."""
    text = page.path.read_text(encoding="utf-8", errors="replace")
    kinds = []
    for kind, pattern in TOKEN_PATTERNS:
        text, count = pattern.subn("", text)  # so that a key is not also named as the more general kind after it
        if count:
            kinds.append(kind)
    return kinds


def index_text(found: list[Page]) -> str:
    rows = []
    for page in found:
        about = page.summary.replace("|", "\\|")
        covers = ", ".join(f"`{path}`" for path in page.covers)
        rows.append(f"| [{page.name}]({page.name}.md) | {about} | {covers} |\n")
    return ("# Project wiki\n\nOne line per page, written by `wiki.py`. Do not edit this file.\n\n"
            "| Page | About | Covers |\n|---|---|---|\n" + "".join(rows))


def write_text(path: Path, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)


def _hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def _file_fingerprint(path: str | Path) -> str:
    try:
        with open(path, "rb") as file:
            return _hash(file.read().replace(b"\r\n", b"\n"))
    except OSError:
        return "unreadable"


def fingerprint(project: Path, covered: str) -> str | None:
    """A hash of the content that is the same in every clone; None when nothing is there."""
    path = project / covered
    if not path.is_dir():
        return _file_fingerprint(path) if path.exists() else None
    files = []
    for folder, folders, names in os.walk(path):
        folders[:] = [name for name in folders if name not in GENERATED and not name.startswith(".")]
        files += [Path(folder, name) for name in names if not name.startswith(".")]
    return _hash(os.fsencode("\n".join(sorted(f"{file.relative_to(path).as_posix()} {_file_fingerprint(file)}" for file in files))))


def changes(project: Path, page: Page, recorded: dict) -> list[tuple[str, str]]:
    """Why the page may no longer be true, as kinds of problem and details. `recorded` is what RECORDS holds."""
    if not page.covers:
        checked = _date(page.checked)
        if not checked:
            return [("recheck", "never checked")]
        too_old = date.today() - checked > timedelta(days=MAX_AGE_DAYS)
        return [("old", f"checked {page.checked}, more than {MAX_AGE_DAYS} days ago")] if too_old else []
    known = recorded.get(page.name)
    found = [] if known else [("recheck", "never checked")]
    for covered in page.covers:
        now = fingerprint(project, covered)
        if now is None:
            found.append(("gone", f"{covered} is not there{' (patterns are not supported)' if '*' in covered else ''}"))
        elif known and covered not in known:
            found.append(("recheck", f"{covered} was never checked"))
        elif known and known[covered] != now:
            found.append(("recheck", f"{covered} changed"))
    return found


def read_records(wiki: Path) -> dict | None:
    """What RECORDS holds, or None when it cannot be read, as after a merge conflict."""
    path = wiki / RECORDS
    if not path.is_file():
        return {}
    try:
        records = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return None
    return records if isinstance(records, dict) and all(isinstance(value, dict) for value in records.values()) else None


def covering(found: list[Page], paths: list[str]) -> list[Page]:
    """The pages that cover one of the paths, a folder above it, or something in it."""
    def touch(covered: str, path: str) -> bool:
        return path in (covered, ".") or path.startswith(covered + "/") or covered.startswith(path + "/")

    return [page for page in found if any(touch(covered, path) for covered in page.covers for path in paths)]


def _in_project(project: Path, path: str) -> str:
    """The path relative to the project. It is read from the current folder, or from the project when it is only there."""
    from_here, from_project = os.path.abspath(path), os.path.join(project, path)
    chosen = from_project if os.path.exists(from_project) and not os.path.exists(from_here) else from_here
    for candidate in (chosen, os.path.realpath(chosen)):  # the second for a path that goes through a link to the project
        relative = Path(os.path.relpath(candidate, os.path.realpath(project))).as_posix()
        if relative.split("/")[0] != "..":
            return relative
    raise WrongUse(f"{path} is outside the project")


def _named(wiki: Path, found: list[Page], names: list[str]) -> list[Page]:
    """The pages with these names: payment, payment.md or a path that ends in wiki/payment.md."""
    chosen = []
    for name in names:
        bare = name[:-3] if name.endswith(".md") else name
        page = next((page for page in found if bare == page.name or bare.endswith(f"{wiki.name}/{page.name}")), None)
        if not page:
            raise WrongUse(f'no page "{name}"')
        chosen.append(page)
    return chosen


def _problems(wiki: Path, page: Page, recorded: dict, kinds: tuple[str, ...] = ()) -> list[str]:
    """The page's problems, one line each: all of them, or only those of some kinds."""
    found = [("format", detail) for detail in page.problems]
    found += [("secret", kind) for kind in secrets(page)]
    found += [("link", f"{target} is not there") for target in broken_links(page)]
    found += changes(wiki.parent, page, recorded)
    return [f"{kind}  {wiki.name}/{page.name}.md  {detail}" for kind, detail in found if not kinds or kind in kinds]


def _ok(count: int) -> str:
    return f"ok: {count} page{'' if count == 1 else 's'}"


def name_pages(wiki: Path, paths: list[str]) -> int:
    wanted = [_in_project(wiki.parent, path) for path in paths]
    recorded = read_records(wiki) or {}
    named = covering(pages(wiki), wanted)
    for page in named:
        reasons = "; ".join(detail for _, detail in changes(wiki.parent, page, recorded))
        print("  ".join([f"{wiki.name}/{page.name}.md", page.summary] + ([f"recheck: {reasons}"] if reasons else [])))
    if not named:
        print("no page covers these files")
    return 0


def check(wiki: Path, names: list[str]) -> int:
    found = pages(wiki)
    chosen = _named(wiki, found, names) if names else found
    recorded = read_records(wiki)
    problems = [f"format  {wiki.name}/{RECORDS}  cannot be read"] if recorded is None else []
    for page in chosen:
        problems += _problems(wiki, page, recorded or {})
    index = wiki / INDEX
    written = index.read_text(encoding="utf-8") if index.is_file() else ""
    if not names and (found or written) and written != index_text(found):
        problems.append(f"index  {wiki.name}/{INDEX}  does not match the pages: run python3 {wiki.name}/wiki.py index")
    print("\n".join(problems) if problems else _ok(len(chosen)))
    return 1 if problems else 0


def _write_date(path: Path) -> None:
    """Set the `checked` line of the header and touch nothing else, line endings included."""
    with open(path, encoding="utf-8", newline="") as file:
        lines = file.read().splitlines(keepends=True)
    end = next(number for number, line in enumerate(lines) if number and line.rstrip() == "---")
    old = [number for number in range(1, end) if lines[number].startswith("checked:")]
    start, stop = (old[0], old[0] + 1) if old else (end, end)
    lines[start:stop] = [f"checked: {date.today().isoformat()}" + ("\r\n" if lines[0].endswith("\r\n") else "\n")]
    with open(path, "w", encoding="utf-8", newline="") as file:
        file.write("".join(lines))


def record(wiki: Path, names: list[str]) -> int:
    found = pages(wiki)
    chosen = _named(wiki, found, names)
    refused = [line for page in chosen for line in _problems(wiki, page, {}, ("format", "secret", "gone"))]
    if refused:
        print("\n".join([*refused, "nothing was written"]))
        return 1
    recorded = read_records(wiki) or {}
    for page in chosen:
        _write_date(page.path)
        recorded[page.name] = {covered: fingerprint(wiki.parent, covered) for covered in page.covers}
    known = {page.name for page in found if page.covers}
    recorded = {name: prints for name, prints in recorded.items() if name in known}
    write_text(wiki / RECORDS, json.dumps(recorded, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    write_text(wiki / INDEX, index_text(found))
    print(_ok(len(chosen)))
    return 0


def main(argv: list[str]) -> int:
    wiki = Path(os.path.abspath(__file__)).parent
    command, rest = (argv[0], argv[1:]) if argv else ("", [])
    try:
        if command == "for" and rest:
            return name_pages(wiki, rest)
        if command == "check":
            return check(wiki, rest)
        if command == "checked" and rest:
            return record(wiki, rest)
    except WrongUse as error:
        print(error, file=sys.stderr)
        return 2
    if command == "index":
        write_text(wiki / INDEX, index_text(pages(wiki)))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
