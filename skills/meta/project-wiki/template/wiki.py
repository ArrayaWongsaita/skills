# flake8: noqa
# fmt: off
# type: ignore
"""Written by the project-wiki skill. Do not edit this copy: the skill replaces it on update.

The wiki keeps what the code cannot tell you, one page per part of the project. This script prints what it says about the
files you will touch and the work you will do, and which pages your change may have made wrong.

    python3 wiki/wiki.py for "<what you will do, and other words for the things it touches>" [path]...
                                             what to know before you start: the lines that fit best, page by page
    python3 wiki/wiki.py check               before you finish: the pages about what you changed, and every problem
    python3 wiki/wiki.py check <page>...     each of these pages below what changed since it was checked
    python3 wiki/wiki.py checked <page>...   after you compared a page with the code: records that it is true now

`check` also writes index.md again, as after a merge conflict in it. The files in checked/ hold fingerprints for this script only.
The header of a page:
    summary  what the page is about, in one line
    covers   files and folders whose change can make the page wrong: `check` names the page after it
    about    files, folders and patterns (*, **) that the page is about, although a change there leaves it true
    checked  the date, only in a page without `covers`: this script writes it
Exit codes: 0 nothing to do, 1 something to look at, 2 wrong use.
"""
from __future__ import annotations

import fnmatch
import hashlib
import itertools
import math
import os
import posixpath
import re
import shlex
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import unquote

HEADINGS = ("Rules", "Decisions", "Pitfalls", "Facts")
FIELDS = ("summary", "covers", "about", "checked")
MAX_WORDS = 600
MAX_SUMMARY = 120
MAX_AGE_DAYS = 90  # for a page without `covers`
SHOWN_WORDS = 600  # that `for` prints: the lines that fit best, from whichever pages
SHOWN_NAMES = 3  # pages that `for` only names, because they fit as a whole and none of their lines is among the best
KIND_WEIGHT = {"Rules": 2.0, "Facts": 0.6}  # breaking a rule costs the most, not knowing a fact the least
PAGE_WEIGHT = 0.15  # how much of the fit of its whole page a line gets
SHOWN_CHANGES = 40  # changed lines that `check <page>` prints; when there are more, it prints the command that shows them
SHOWN_CHECKED = 3000  # words that `check` prints of the pages; the rest it only names. Agents cut off what is much longer
ADVICE = {  # what to do about a kind of problem, printed once below the lines that name it
    "gone": "gone: find where it went and correct the header, or delete the page when its part is gone.",
    "old": "old: look at the sources of the page again, then run `checked`.",
    "link": "link: correct it. A file that is meant to be missing is written without backticks.",
    "secret": "secret: take it out, and tell the user which kind it is: when it was committed, only replacing it helps.",
}
CORRECT = ("Correct each sentence that is no longer true. "
           'When a decision was turned round, the old one stays behind "Dropped:", with the reason that it had.')
ADD = ("Did the user give a rule or a reason that the code cannot show, or did something fail that the next agent would try again? "
       "Then add a line for it, or widen one. Otherwise add nothing: explain your own choices in the code.")
INDEX = "index.md"
RECORDS = "checked"  # a folder: each comparison of a page is a new file in it, so that branches have nothing to join
LEFT_OUT = ("node_modules", "__pycache__", "venv")  # of a covered folder, also when no .gitignore names them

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
FILE = re.compile(r"(?:[\w@.()\[\]-]+/)+[\w@.()\[\]-]*\.\w+")  # src/pay.ts, and not api/users, src/*.ts or src/<name>.ts
THAI = re.compile(r"[\u0E00-\u0E7F]")
RECORD = re.compile(r"([a-z0-9-]+)\.[0-9a-f]{8}")  # the page and an id


Rule = tuple[bool, bool, list[str]]  # a line of a .gitignore: leaves out or takes back in, only folders, the pattern in parts
Records = dict[str, dict[str, dict[str, str]]]  # {page: {covered path: {its fingerprint when it was compared: the name of the record}}}


class WrongUse(Exception):
    pass


@dataclass(eq=False)  # a page is itself and no other, so it can be a key
class Page:
    name: str  # its path in the wiki, without .md
    path: Path
    summary: str = ""
    covers: list[str] = field(default_factory=list)  # files and folders, relative to the project
    about: list[str] = field(default_factory=list)  # the same, and patterns
    checked: str = ""
    body: str = ""
    problems: list[str] = field(default_factory=list)  # what is wrong with its form
    secrets: list[str] = field(default_factory=list)  # the kinds of secret in it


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
    for name, paths in (("covers", page.covers), ("about", page.about)):
        for item in _items(fields.get(name, "")):
            path = posixpath.normpath(item)
            if path.startswith("/") or path.split("/")[0] == "..":
                page.problems.append(f'{name} "{item}" is outside the project')
            elif not path.strip("./*"):
                page.problems.append(f'{name} "{item}" is the whole project: name the files')
            elif path.split("/")[0] == page.path.parent.name:
                page.problems.append(f'{name} "{item}" is the wiki itself')
            else:
                paths.append(path)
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
        page.problems.append(f"{words} words, at most {MAX_WORDS}. Whoever adds a line also makes room for it: move one subject, with all its "
                             "reasons, to a page of its own")


def without_secrets(text: str) -> tuple[str, list[str]]:
    """The text with the kind of each secret in its place, as in [github-token], and the kinds."""
    kinds = []
    for kind, pattern in TOKEN_PATTERNS:  # a key that is taken out is not also named as the more general kind after it
        text, count = pattern.subn(f"[{kind}]", text)
        if count:
            kinds.append(kind)
    return text, kinds


def read_page(path: Path) -> Page:
    """The page, without its secrets: nothing made from it can print one or copy it into the index."""
    page = Page(path.stem, path)
    try:
        text = path.read_text(encoding="utf-8-sig", errors="surrogateescape")
    except OSError:
        page.problems.append("cannot be read")
        return page
    text, page.secrets = without_secrets(text)
    if re.search("[\udc80-\udcff]", text):  # what stands for a byte that is not UTF-8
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


@dataclass(eq=False)
class Line:
    """A piece of a page that can stand alone: an item of a list with all that is below it, or a paragraph."""
    page: Page
    heading: str
    text: str


ITEM = re.compile(r"[-*+] |\d+[.)] ")


def lines_of(page: Page) -> list[Line]:
    found: list[Line] = []
    heading = fence = ""
    goes_on = after_empty = False  # `goes_on`: the next line can still belong to the last piece
    for raw in page.body.split("\n"):
        mark = re.match(r"\s*(`{3,}|~{3,})", raw)
        title = None if fence else HEADING.match(raw)
        inside = bool(fence) or raw[:1].isspace()  # what is indented belongs to an item, also below an empty line
        if title:
            heading, goes_on = title.group(1), False
        elif not raw.strip() and not fence:
            goes_on, after_empty = goes_on and bool(ITEM.match(found[-1].text)), True
            continue
        elif goes_on and (inside or not after_empty and not ITEM.match(raw)):
            found[-1].text += "\n" + raw
        else:
            found.append(Line(page, heading, raw))
            goes_on = True
        after_empty = False
        if mark:
            fence = "" if fence and mark.group(1).startswith(fence) else fence or mark.group(1)
    return found


ENDINGS = ("ations", "ation", "ities", "ity", "ings", "ing", "als", "al", "ied", "ies", "ed", "es", "ly", "s", "e", "y")
COMMON = frozenset("""a about after again all also an and any are as at be because been before being between both but by can could did
do does done during each even every for from get gets go goes going had has have here how if in into is it its itself just made make
makes may might more most must no not now of off on once one only or other our out over per same should so some still such than that
the their them then there these they thing things this those through to too under until up us use used uses using very was way we were
what when where which while who whose why will with without would yet you your""".split())


def _stem(word: str) -> str:
    """The word without its ending, at most six letters: refund, refunds and refunded are one word, and so are category and categories."""
    ending = next((ending for ending in ENDINGS if word.endswith(ending) and len(word) - len(ending) > 2 and not word.endswith("ss")), "")
    return word[:len(word) - len(ending)][:6]


def _terms(text: str) -> list[str]:
    """What can be compared: the words of a text, in lower case and without endings, and those in camelCase and snake_case. Scripts
    that put no spaces between words, such as Thai, are cut into pieces of three letters."""
    text = re.sub(r"\]\([^)]*\)", "]", text)  # the target of a link is no word
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text).lower()
    found = []
    for run in re.findall(r"\d+(?:[.,:]\d+)*|[a-z\u00df-\u024f]+|[\u0370-\u1fff\u2e80-\uffdc]+", text):
        if run[0] > "\u036f":
            found += [run[start:start + 3] for start in range(max(1, len(run) - 2))]
        elif run[0].isdigit():
            found.append(run)
        elif run not in COMMON and len(run) > 1:
            found.append(_stem(run))
    return found


def fits(lines: list[Line], words: str, paths: str = "") -> list[float]:
    """How well each line fits the words, by BM25: a word that stands in few lines counts more, and a long line gets no more for
    its length. The words of paths count less, and so do those of the page's summary."""
    wanted = {term: 0.3 for term in _terms(paths)} | {term: 1.0 for term in _terms(words)}
    counts = []
    for line in lines:
        count = Counter(_terms(line.text))
        for term in set(_terms(line.page.summary)):
            count[term] += 0.5
        counts.append(count)
    spread = Counter(term for count in counts for term in count if count[term] >= 1)
    rare = {term: math.log(1 + (len(lines) - spread[term] + 0.5) / (spread[term] + 0.5)) for term in wanted}
    mean = sum(sum(count.values()) for count in counts) / max(1, len(counts)) or 1
    result = []
    for count in counts:
        size = 1.2 * (0.6 + 0.4 * sum(count.values()) / mean)
        result.append(sum(weight * rare[term] * count[term] * 2.2 / (count[term] + size) for term, weight in wanted.items() if term in count))
    return result


def broken_links(page: Page) -> list[str]:
    text = CODE_SPAN.sub("", without_code_blocks(page.body))
    targets = (unquote((angled or bare).split("#")[0]) for angled, bare in LINK.findall(text))
    return [target for target in dict.fromkeys(targets)
            if not re.match(r"[A-Za-z][A-Za-z0-9+.-]*:", target) and not os.path.exists(page.path.parent / target)]


def lost_files(project: Path, page: Page) -> list[str]:
    """Files of the project that the text names in backticks and that are not there."""
    spans = (span.group().strip("`").strip() for span in CODE_SPAN.finditer(without_code_blocks(page.body)))
    named = dict.fromkeys(posixpath.normpath(span) for span in spans if FILE.fullmatch(span))
    return [path for path in named if path.split("/")[0] != ".." and (project / path.split("/")[0]).is_dir()
            and not (project / path).exists() and not _ignored(project, project / path)]


def index_text(found: list[Page]) -> str:
    """A list and not a table: a formatter would pad the cells of a table on every run."""
    rows = []
    for page in found:
        rows.append(f"- [{page.name}]({page.name}.md): {page.summary}\n")
    return "# Project wiki\n\nOne line per page, written by `wiki.py`. Do not edit this file.\n\n" + "".join(rows)


def write_text(path: Path, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)


def write_index(wiki: Path, found: list[Page]) -> None:
    """INDEX again, when it says something else than the pages do. A formatter may have broken its lines."""
    path = wiki / INDEX
    written = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    if "".join(written.split()) != "".join(index_text(found).split()):
        write_text(path, index_text(found))


def _hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def _content_fingerprint(data: bytes) -> str:
    return _hash(data.replace(b"\r\n", b"\n"))


def _file_fingerprint(path: str | Path) -> str:
    try:
        with open(path, "rb") as file:
            return _content_fingerprint(file.read())
    except OSError:
        return "unreadable"


def _ignore_rules(folder: Path) -> list[Rule]:
    """The lines of the .gitignore in a folder."""
    try:
        text = (folder / ".gitignore").read_text(encoding="utf-8-sig", errors="surrogateescape")
    except OSError:
        return []
    rules = []
    for line in map(str.rstrip, text.split("\n")):
        pattern = line[1:] if line.startswith("!") else line
        parts = pattern.strip("/").split("/")
        if line.startswith("#") or not parts[0]:
            continue
        if "/" not in pattern.rstrip("/"):  # a name alone counts in every folder below
            parts.insert(0, "**")
        rules.append((not line.startswith("!"), pattern.endswith("/"), parts))
    return rules


def _fits(names: tuple[str, ...], pattern: list[str]) -> bool:
    if not pattern:
        return not names
    if pattern[0] == "**":
        return bool(names) if len(pattern) == 1 else any(_fits(names[start:], pattern[1:]) for start in range(len(names)))
    if not names or not fnmatch.fnmatchcase(os.fsencode(names[0]), os.fsencode(pattern[0])):  # for git, ? is one byte
        return False
    return _fits(names[1:], pattern[1:])


def _rules_above(project: Path, path: Path) -> dict[Path, list[Rule]]:
    """The rules of each .gitignore above a path, from the top of the repository on."""
    top = next((above for above in (project, *project.parents) if (above / ".git").exists()), project)
    return {above: _ignore_rules(above) for above in path.parents if above == top or top in above.parents}


def _left_out(rules: dict[Path, list[Rule]], path: Path, is_folder: bool) -> bool:
    left_out = False
    for above in reversed(path.parents):  # the last line that fits decides, and the deeper file comes last
        for leaves_out, only_folders, pattern in rules.get(above, ()):
            if (is_folder or not only_folders) and _fits(path.relative_to(above).parts, pattern):
                left_out = leaves_out
    return left_out


def _ignored(project: Path, path: Path) -> bool:
    """Whether a path of the project, or a folder above it, is left out: a build makes it, and a fresh clone does not have it."""
    rules = _rules_above(project, path)
    return any(part.name in LEFT_OUT or _left_out(rules, part, part != path) for part in (path, *path.parents) if project in part.parents)


def files_in(project: Path, folder: Path) -> list[Path]:
    """The files of a covered folder that count: not what a .gitignore names, not LEFT_OUT, and no name that starts with a
    dot. The .gitignore files are read here, because git may be missing or refuse to answer where an agent runs.
    When they name everything in the folder, all of it counts: `covers` names the folder all the same."""
    rules = _rules_above(project, folder)

    def counts(path: Path, is_folder: bool) -> bool:
        return not (path.name.startswith(".") or path.name in LEFT_OUT or _left_out(rules, path, is_folder))

    def walk(read_rules: bool) -> list[Path]:
        files = []
        for place, folders, names in os.walk(folder):
            here = Path(place)
            if read_rules:
                rules[here] = _ignore_rules(here)
            folders[:] = [name for name in folders if counts(here / name, True)]
            files += [here / name for name in names if counts(here / name, False)]
        return files

    files = walk(True)
    if not files:
        rules.clear()
        files = walk(False)
    return files


def fingerprint(project: Path, covered: str) -> str | None:
    """A hash of the content that is the same in every clone; None when nothing is there."""
    path = project / covered
    if not path.is_dir():
        return _file_fingerprint(path) if path.exists() else None
    files = files_in(project, path)
    return _hash(os.fsencode("\n".join(sorted(f"{file.relative_to(path).as_posix()} {_file_fingerprint(file)}" for file in files))))


def changes(project: Path, page: Page, recorded: Records) -> list[tuple[str, str]]:
    """Why the page may no longer be true, as kinds of problem and details."""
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
            found.append(("gone", f"{covered} is not there{' (patterns work only in `about`)' if '*' in covered else ''}"))
        elif known and covered not in known:
            found.append(("recheck", f"{covered} was never checked"))
        elif known and now not in known[covered]:
            found.append(("recheck", f"{covered} changed"))
    return found


def record_files(wiki: Path) -> dict[str, list[Path]]:
    """The files in RECORDS by the name of their page: one, or more after a merge of branches that both compared it."""
    found: dict[str, list[Path]] = {}
    for path in sorted((wiki / RECORDS).glob("*")):
        name = RECORD.fullmatch(path.name)
        if name:
            found.setdefault(name.group(1), []).append(path)
    return found


def _key(record: str, path: str) -> str:
    """What stands for a covered path in a record. In each record it is another one, so that no line is in two of them: git takes a
    new file with lines of a deleted one for that file with a new name, and then branches that both compared a page are in conflict."""
    return _hash(os.fsencode(f"{record} {path}"))


def read_records(wiki: Path, found: list[Page]) -> Records:
    recorded: Records = {}
    files = record_files(wiki)
    for page in found:
        for path in files.get(page.name, []):
            prints = dict(re.findall(r"^(\w+) (\w+)$", path.read_text(encoding="utf-8", errors="replace"), re.M))
            for covered in page.covers:
                print_ = prints.get(_key(path.name, covered))
                if print_:
                    recorded.setdefault(page.name, {}).setdefault(covered, {})[print_] = path.name
    return recorded


def write_record(wiki: Path, page: str, prints: dict[str, str], beside: bool = False) -> None:
    """A new file for this comparison, in place of the others of the page or `beside` them. The same comparison gives the same file."""
    rows = sorted(prints.items())
    path = wiki / RECORDS / f"{page}.{_hash(os.fsencode(' '.join(itertools.chain(*rows))))[:8]}"
    text = "".join(f"{_key(path.name, covered)} {print_}\n" for covered, print_ in rows)
    for old in record_files(wiki).get(page, []):
        if old != path and not beside:
            old.unlink()
    if text and not (path.is_file() and path.read_text(encoding="utf-8", errors="replace") == text):
        path.parent.mkdir(exist_ok=True)
        write_text(path, text)


def drop_lost_records(wiki: Path, found: list[Page]) -> None:
    """Those of pages that are not there any more."""
    files = record_files(wiki)
    for name in set(files) - {page.name for page in found}:
        for path in files[name]:
            path.unlink()


def _in_pattern(names: list[str], pattern: list[str], is_folder: bool) -> bool:
    """Whether a path fits, lies in a folder that does, or is a folder that can hold something that does."""
    if not names or not pattern:
        return not pattern or is_folder
    if pattern[0] == "**":
        return is_folder or any(_in_pattern(names[start:], pattern[1:], False) for start in range(len(names)))
    part = re.sub(r"[?[]", r"[\g<0>]", pattern[0])  # only * is special: app/[id] is the name of a folder
    return fnmatch.fnmatchcase(names[0], part) and _in_pattern(names[1:], pattern[1:], is_folder)


def _is_there(project: Path, named: str) -> bool:
    """Whether the project has a path of `about`, or something that fits its pattern."""
    pattern = named.split("/")
    fixed = project.joinpath(*itertools.takewhile(lambda part: "*" not in part, pattern))
    if "*" not in named:
        return fixed.exists()
    for place, folders, files in os.walk(fixed):
        here = Path(place).relative_to(project).parts
        if any(_in_pattern([*here, name], pattern, False) for name in folders + files):
            return True
        folders[:] = [name for name in folders if name not in (".git", *LEFT_OUT) and _in_pattern([*here, name], pattern, True)]
    return False


def _inside(path: str, folders: list[str]) -> bool:
    """Whether the path is one of these files, or in one of these folders."""
    return any(path == folder or path.startswith(folder + "/") for folder in folders)


def _missing(path: str) -> int:
    """How many names at the end of the path are not there."""
    count = 0
    while not os.path.exists(path) and os.path.dirname(path) != path:
        path, count = os.path.dirname(path), count + 1
    return count


def _in_project(project: Path, path: str) -> str:
    """The path relative to the project. It is read from the current folder, or from the project when more of it is there."""
    chosen = min(os.path.abspath(path), os.path.normpath(project / path), key=_missing)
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


def problems_of(wiki: Path, page: Page, recorded: Records) -> list[tuple[str, str]]:
    """Everything that is wrong with a page, as kinds and details."""
    found = [("format", detail) for detail in page.problems]
    found += [("secret", kind) for kind in page.secrets]
    found += [("link", f"{target} is not there") for target in broken_links(page)]
    found += [("link", f"{path} is not there") for path in lost_files(wiki.parent, page)]
    found += [("gone", f"{named} is not there") for named in page.about if not _is_there(wiki.parent, named)]
    return found + changes(wiki.parent, page, recorded)


def _nearness(project: Path, page: Page, paths: list[str]) -> float:
    """How closely a page is about one of the paths: 3 when `covers` names it, half of that for the other files of the same folder
    or what `about` names, and less for a pattern the wider it is."""
    best = 0.0
    for path in paths:
        names, folder = path.split("/"), posixpath.dirname(path)
        if path == ".":
            best = max(best, 1)
        for named in page.covers:
            if named == path or named.startswith(path + "/") or path.startswith(named + "/"):
                best = max(best, 3)
            elif folder and folder == posixpath.dirname(named):
                best = max(best, 1.5)
        for named in page.about:
            if named == path or named.startswith(path + "/"):
                best = max(best, 1.5)
            elif _in_pattern(names, named.split("/"), (project / path).is_dir()):
                exact = sum(0 if not part.strip("*.") else 0.5 if "*" in part else 1 for part in named.split("/"))
                best = max(best, 0.75 * min(1, exact / len(names)))
    return best


def _is_path(project: Path, text: str) -> bool:
    return os.path.exists(text) or (project / text).exists() or not re.search(r"\s", text) and bool(re.search(r"[/.\\]", text))


def best_lines(lines: list[Line], scores: list[float]) -> list[Line]:
    """The lines with the highest scores that fit into SHOWN_WORDS, the best first."""
    chosen, room = [], SHOWN_WORDS
    for score, line in sorted(zip(scores, lines), key=lambda pair: -pair[0]):
        size = word_count(line.text)
        if score > 0 and (size <= room or not chosen):
            chosen.append(line)
            room -= size
    return chosen


def tell(wiki: Path, asked: list[str]) -> int:
    """What the wiki says about the work and the paths in `asked`: the lines that fit best, page by page, and the names of other pages
    that fit at least half as well as the best one."""
    project, found = wiki.parent, pages(wiki)
    recorded = read_records(wiki, found)
    paths = list(dict.fromkeys(_in_project(project, text) for text in asked if _is_path(project, text)))
    words = " ".join(text for text in asked if not _is_path(project, text))
    lines = [line for page in found for line in lines_of(page)]
    names = " ".join(posixpath.basename(path) for path in paths)
    whole = [Line(page, "", "\n".join(line.text for line in lines if line.page is page)) for page in found]
    fit_of = dict(zip(found, fits(whole, words, names)))
    near = {page: _nearness(project, page, paths) for page in found}
    own = [fit + near[line.page] for line, fit in zip(lines, fits(lines, words, names))]
    scores = [score and (score + PAGE_WEIGHT * fit_of[line.page]) * KIND_WEIGHT.get(line.heading, 1) for line, score in zip(lines, own)]
    chosen = best_lines(lines, scores)
    terms = set(_terms(words))
    if lines and len(terms & {term for line in lines for term in _terms(line.text)}) < len(terms) / 5:
        print("The pages have hardly any of these words. Ask again in their language, or with other words.")
    if not chosen:
        print(f"nothing in {wiki.name}/ about this")
    shown = dict.fromkeys(line.page for line in chosen)
    for page in shown:
        doubts = [detail for _, detail in changes(project, page, recorded)]
        if len(doubts) > 3:
            doubts[3:] = [f"{len(doubts) - 3} more"]
        print(f"{wiki.name}/{page.name}.md" + (f"  recheck: {'; '.join(doubts)}" if doubts else ""))
        heading = ""
        for line in [line for line in lines if line.page is page and line in chosen]:
            if line.heading != heading:
                heading = line.heading
                print(f"  {heading}")
            print("  " + line.text.rstrip().replace("\n", "\n  "))
    left = sum(line.page in shown for line in lines) - len(chosen)
    if left:
        print(f"These lines fit best. {left} more on these pages fit less or not at all: for more about one thing, ask again with its words.")
    worth = {page: fit_of[page] + near[page] for page in found}
    others = [page for page in found if page not in shown and 2 * worth[page] >= max(worth.values()) > 0]
    if others:
        print("Not shown, and maybe about this too:")
    for page in sorted(others, key=lambda page: -worth[page])[:SHOWN_NAMES]:
        print(f"  {wiki.name}/{page.name}.md  {page.summary}")
    return 0


def _git(project: Path, *args: str) -> str | None:
    """What git prints; None when it is not there, refuses or takes too long. It takes no lock, and [id] in a path is no pattern."""
    command = ["git", "-C", str(project), "-c", "core.quotePath=false", "--no-optional-locks", "--literal-pathspecs", *args]
    try:
        run = subprocess.run(command, capture_output=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return run.stdout.decode("utf-8", errors="surrogateescape") if run.returncode == 0 else None


def uncommitted(project: Path) -> list[str] | None:
    """The files that were changed and not committed, relative to the project; None when git does not tell."""
    top = _git(project, "rev-parse", "--show-prefix")
    status = _git(project, "status", "--porcelain", "--untracked-files=all", "--no-renames", "-z")
    if top is None or status is None:
        return None
    start = 3 + len(top.rstrip("\n"))
    return [entry[start:] for entry in status.split("\0") if len(entry) > 3 and entry[3:].startswith(top.rstrip("\n"))]


def added_in(wiki: Path) -> dict[str, str]:
    """For each record the commit that added it: the covered files looked there as they were compared."""
    found: dict[str, str] = {}
    commit = ""
    log = _git(wiki.parent, "log", "-n", "500", "--no-color", "--format=commit %h", "--name-only", "--diff-filter=A", "--no-renames", "--",
               f"{wiki.name}/{RECORDS}") or ""
    for line in log.split("\n"):
        if line.startswith("commit "):
            commit = line[7:]
        elif line:
            found.setdefault(posixpath.basename(line), commit)
    return found


def changed_lines(diff: str) -> list[str]:
    """The changed lines of a diff without context, below the name of each file."""
    found, before, in_header = [], "", True
    for line in diff.split("\n"):
        if line.startswith("diff --git "):
            in_header = True
        elif line.startswith("@@"):
            in_header = False
        elif in_header and line.startswith("--- "):
            before = line[4:]
        elif in_header and line.startswith("+++ "):
            found.append(f"{before} (deleted)" if line[4:] == "/dev/null" else line[4:] + (" (new)" if before == "/dev/null" else ""))
        elif not in_header and line[:1] in ("+", "-") and line[1:].strip():
            found.append(line)
    return found


def what_changed(wiki: Path, page: Page, recorded: Records, bases: dict[str, str]) -> list[str]:
    """The changed lines of the covered files since the page was checked, or the command that shows them when they are many. `bases`
    is what `added_in` found."""
    project, since, unknown = wiki.parent, {}, []
    for covered in page.covers:
        known = recorded.get(page.name, {}).get(covered, {})
        if known and fingerprint(project, covered) not in known:
            commit = next((bases[name] for print_, name in known.items() if name in bases and _was(project, covered, bases[name], print_)), None)
            if commit:
                since.setdefault(commit, []).append(covered)
            else:
                unknown.append(covered)
    result = []
    for commit, paths in since.items():
        diff = _git(project, "diff", "--no-color", "--no-ext-diff", "--no-prefix", "--no-renames", "-U0", "--relative", commit, "--", *paths)
        untracked = _git(project, "ls-files", "--others", "--exclude-standard", "--", *paths)
        lines = changed_lines(diff or "") + [f"{name} (new)" for name in (untracked or "").splitlines()]
        count = sum(line[0] in "+-" for line in lines)
        result += lines if count <= SHOWN_CHANGES else [f"{count} lines changed: git diff {commit} -- {shlex.join(paths)}"]
    if unknown:
        result.append(f"What changed in {', '.join(unknown)} is not known: compare the page with it as it is now.")
    return result


def _was(project: Path, covered: str, commit: str, print_: str) -> bool:
    """Whether a file had this fingerprint in the commit that recorded it. A folder is taken on trust: hashing one from git is slow."""
    if (project / covered).is_dir():
        return True
    text = _git(project, "show", f"{commit}:./{covered}")
    return text is not None and _content_fingerprint(text.encode("utf-8", errors="surrogateescape")) == print_


def check(wiki: Path, names: list[str]) -> int:
    found = pages(wiki)
    chosen = _named(wiki, found, names) if names else found
    try:
        drop_lost_records(wiki, found)
        if found or (wiki / INDEX).is_file():
            write_index(wiki, found)
    except OSError:
        pass  # whoever may only read the project can check it all the same
    return report(wiki, chosen, read_records(wiki, found), named=bool(names))


def _indented(lines: list[str]) -> list[str]:
    return ["    " + line.replace("\n", "\n    ") for line in lines]


def _beside(page: Page, change: list[str]) -> str:
    """A page below what changed since it was checked, so that the two can be compared at once."""
    says = [f"{line.heading or 'No heading'}: " + re.sub(r"^[-*+] ", "", line.text.rstrip()) for line in lines_of(page)]
    return "\n".join([*_indented(change), "  The page says:", *_indented(says)])


def _is_mine(wiki: Path, page: Page, found: list[tuple[str, str]], mine: list[str]) -> bool:
    """Whether the page is open because of who asks: a file that it covers has changes that are not committed, or it was never
    compared and no commit has it like that."""
    if any(_inside(name, page.covers) for name in mine):
        return True
    path = f"{wiki.name}/{page.name}.md"
    return any(detail.endswith("never checked") for _, detail in found) and (path in mine or not _git(wiki.parent, "ls-files", "--", path))


def _is_new_ground(wiki: Path, chosen: list[Page], mine: list[str]) -> bool:
    """Whether something changed, no page covers any of it, and nobody wrote on a page either."""
    work = [name for name in mine if not _inside(name, [wiki.name, "AGENTS.md", "CLAUDE.md"])]
    return bool(work) and not any(f"{wiki.name}/{page.name}.md" in mine or any(_inside(name, page.covers) for name in work) for page in chosen)


def report(wiki: Path, chosen: list[Page], recorded: Records, named: bool = False, show: bool = True) -> int:
    """Print the problems of the pages and what to do about them, and the pages whose files have changes that are not committed:
    whoever made those has to correct the page, and knows what they are. The other pages are only named, because a commit is
    mostly somebody else's change, such as a merge, and not the task of who asks. `named` pages are all printed, each below what
    changed. Without `show` none is."""
    problems = {page: problems_of(wiki, page, recorded) for page in chosen}
    mine = uncommitted(wiki.parent)
    learned = [f"No page covers what you changed. {ADD}"] if show and not named and _is_new_ground(wiki, chosen, mine or []) else []
    if not any(problems.values()):
        print("\n".join([f"ok: {len(chosen)} page{'' if len(chosen) == 1 else 's'}", *learned]))
        return 0
    bases = added_in(wiki) if named else {}
    kinds, shown, more, committed, room = set(), [], [], [], SHOWN_CHECKED
    for page, found in problems.items():
        changed = any(kind == "recheck" for kind, _ in found)
        own = named or mine is None or not page.covers or _is_mine(wiki, page, found, mine)
        if changed and not own:
            committed.append(page.name)
            changed, found = False, [(kind, detail) for kind, detail in found if kind != "recheck"]
        for kind, detail in found:
            print(f"{kind}  {wiki.name}/{page.name}.md  {detail}")
            kinds.add(kind)
        if changed and show:
            text = "" if more else _beside(page, what_changed(wiki, page, recorded, bases) if named else [])
            if more or shown and word_count(text) > room:
                more.append(page.name)
            else:
                print(text)
                shown.append(page.name)
                room -= word_count(text)
    command = f"python3 {wiki.name}/wiki.py"
    for kind, advice in ADVICE.items():
        if kind in kinds:
            print(advice)
    if more:
        print(f"Also changed, not shown here: `{command} check {' '.join(more)}` shows them.")
    if committed:
        print(f"Changed in commits: {', '.join(committed)}. If one of those commits is yours, or the wiki is your task, run "
              f"`{command} check <page>...`: it shows each page below what changed. Leave the other pages, and say so in your reply.")
    if shown:
        learned = [f"{CORRECT} {ADD} Then run `{command} checked {' '.join(shown)}`."]
    for line in learned:
        print(line)
    return 1


def _write_date(path: Path, wanted: bool) -> None:
    """Set the `checked` line of the header, or take it out, and touch nothing else, line endings included."""
    with open(path, encoding="utf-8", newline="") as file:
        lines = file.read().splitlines(keepends=True)
    end = next(number for number, line in enumerate(lines) if number and line.rstrip() == "---")
    old = [number for number in range(1, end) if lines[number].startswith("checked:")]
    start, stop = (old[0], old[0] + 1) if old else (end, end)
    new = [f"checked: {date.today().isoformat()}" + ("\r\n" if lines[0].endswith("\r\n") else "\n")] if wanted else []
    if lines[start:stop] != new:
        lines[start:stop] = new
        with open(path, "w", encoding="utf-8", newline="") as file:
            file.write("".join(lines))


def record(wiki: Path, names: list[str]) -> int:
    found = pages(wiki)
    chosen = _named(wiki, found, names)
    refused = [f"{kind}  {wiki.name}/{page.name}.md  {detail}" for page in chosen for kind, detail in problems_of(wiki, page, {})
               if kind in ("format", "secret", "gone")]
    if refused:
        print("\n".join([*refused, "nothing was written"]))
        return 1
    for page in chosen:
        _write_date(page.path, not page.covers)  # with `covers`, the record says more, and dates only cause merge conflicts
        write_record(wiki, page.name, {covered: str(fingerprint(wiki.parent, covered)) for covered in page.covers})
    drop_lost_records(wiki, found)
    write_index(wiki, found)
    print(f"checked: {', '.join(page.name for page in chosen)}")
    found = pages(wiki)
    report(wiki, found, read_records(wiki, found), show=False)
    return 0


def main(argv: list[str]) -> int:
    wiki = Path(os.path.abspath(__file__)).parent
    command, rest = (argv[0], argv[1:]) if argv else ("", [])
    try:
        if command == "for" and rest:
            return tell(wiki, rest)
        if command == "check":
            return check(wiki, rest)
        if command == "checked" and rest:
            return record(wiki, rest)
    except WrongUse as error:
        print(error, file=sys.stderr)
        return 2
    except OSError as error:
        print(error, file=sys.stderr)
        return 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
