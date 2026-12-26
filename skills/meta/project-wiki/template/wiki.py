#!/usr/bin/env python3
"""Written by the project-wiki skill. Do not edit this copy: the skill replaces it on update.

The wiki keeps what the code cannot tell you, one page per part of the project.

    python3 wiki/wiki.py check    every problem, one per line
    python3 wiki/wiki.py index    writes index.md again

A problem is one line: its kind, the file, and what is wrong.
Exit codes: 0 nothing to do, 1 something to look at, 2 wrong use.
"""
from __future__ import annotations

import os
import posixpath
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from urllib.parse import unquote

HEADINGS = ("Rules", "Decisions", "Pitfalls", "Facts")
FIELDS = ("summary", "covers", "checked")
MAX_WORDS = 400
MAX_SUMMARY = 120
INDEX = "index.md"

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


def check(wiki: Path) -> int:
    found = pages(wiki)
    problems = []
    for page in found:
        file = f"{wiki.name}/{page.name}.md"
        problems += [f"format  {file}  {detail}" for detail in page.problems]
        problems += [f"secret  {file}  {kind}" for kind in secrets(page)]
        problems += [f"link  {file}  {target} is not there" for target in broken_links(page)]
    index = wiki / INDEX
    written = index.read_text(encoding="utf-8") if index.is_file() else ""
    if (found or written) and written != index_text(found):
        problems.append(f"index  {wiki.name}/{INDEX}  does not match the pages: run python3 {wiki.name}/wiki.py index")
    print("\n".join(problems) if problems else f"ok: {len(found)} page{'' if len(found) == 1 else 's'}")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    wiki = Path(os.path.abspath(__file__)).parent
    command = argv[0] if argv else ""
    if command == "check":
        return check(wiki)
    if command == "index":
        write_text(wiki / INDEX, index_text(pages(wiki)))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
