#!/usr/bin/env python3
"""Read and update a course's `course.md`: the playground's commands and the outline of chapters.

    course_md.py <course_dir>                       print the outline as JSON
    course_md.py <course_dir> --set NN STATUS       change one chapter's status
    course_md.py <course_dir> --pilot               print the pilot: its chapters, the next one to build, and whether pattern.md is final

`course.md` is the one place a chapter's order and scope are decided; course-builder writes it, and its scripts and
part-slides read it. The format is in references/outline.md.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import asdict, dataclass, replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

STATUSES = ("outline", "pilot", "building", "review", "done")
BUILT = ("pilot", "building", "review", "done")
COMMAND_KEYS = {"Install": "install", "Setup check": "setup", "Run chapter": "chapter"}
OPTIONAL_KEYS = {"Run all": "all"}
COLUMNS = ("NN", "slug", "title", "practises", "builds on", "under test", "status")
# `files` is optional: how many files the learner edits in the chapter (default 1; files given ready-made do not count), with the reason when it is more than one.
COLUMNS_WITH_FILES = (*COLUMNS[:-1], "files", "status")
# `kind` is optional too, after `files`: `practice` (the default: the learner does something a check can fail) or `concept` (slides only, no exercise).
KINDS = ("practice", "concept")
COLUMN_SETS = {
    (False, False): COLUMNS,
    (True, False): COLUMNS_WITH_FILES,
    (False, True): (*COLUMNS[:-1], "kind", "status"),
    (True, True): (*COLUMNS[:-1], "files", "kind", "status"),
}
FILES_MAX = 3
EMPTY_CELLS = ("–", "-", "—")  # how the outline writes a cell with nothing in it
FILES_RE = re.compile(r"^(\d+)\s*(?::\s*(.*))?$")
PILOT_DEFAULT = 3
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
NN_RE = re.compile(r"^\d{2,3}$")


class CourseError(Exception):
    pass


@dataclass(frozen=True)
class Chapter:
    nn: str
    slug: str
    title: str
    practises: str
    builds_on: str
    under_test: str
    status: str
    files: int = 1
    files_reason: str = ""
    kind: str = "practice"

    @property
    def folder_name(self) -> str:
        return f"{self.nn}-{self.slug}"


@dataclass(frozen=True)
class Course:
    chapters_dir: str
    commands: dict[str, str]
    chapters: list[Chapter]
    pilot: tuple[str, ...] = ()

    def practice(self) -> list[Chapter]:
        """The chapters with an exercise; a `concept` chapter has slides only."""
        return [chapter for chapter in self.chapters if chapter.kind == "practice"]

    def chapter(self, nn: str) -> Chapter:
        for chapter in self.chapters:
            if chapter.nn == nn:
                return chapter
        raise CourseError(f"course.md has no chapter {nn}")


def _section(lines: list[str], heading: str) -> list[str]:
    """The lines under `## heading`, up to the next `## `."""
    out: list[str] = []
    inside = False
    for line in lines:
        if line.startswith("## "):
            inside = line[3:].strip().lower() == heading.lower()
            continue
        if inside:
            out.append(line)
    return out


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def parse(text: str) -> Course:
    lines = text.replace("\r\n", "\n").split("\n")
    settings: dict[str, str] = {}
    for line in _section(lines, "Playground"):
        key, sep, value = line.partition(":")
        if sep and key.strip():
            settings[key.strip()] = value.strip()
    chapters_dir = settings.get("Chapters folder", "")
    if not chapters_dir:
        raise CourseError("course.md, ## Playground: 'Chapters folder:' is missing")
    commands = {}
    for key, name in COMMAND_KEYS.items():
        if not settings.get(key):
            raise CourseError(f"course.md, ## Playground: '{key}:' is missing")
        commands[name] = settings[key]
    for key, name in OPTIONAL_KEYS.items():
        if settings.get(key):
            commands[name] = settings[key]

    table = [line for line in _section(lines, "Outline") if line.strip().startswith("|")]
    header = tuple(c.lower() for c in _cells(table[0])) if table else ()
    shape = next((key for key, names in COLUMN_SETS.items() if header == tuple(c.lower() for c in names)), None)
    if len(table) < 2 or shape is None:
        raise CourseError(f"course.md, ## Outline: the table must have the columns {' | '.join(COLUMNS)}, and may have `files` and `kind` columns before `status`")
    with_files, with_kind = shape
    columns = COLUMN_SETS[shape]
    chapters = []
    for line in table[2:]:
        cells = _cells(line)
        if len(cells) != len(columns):
            raise CourseError(f"course.md, ## Outline: a row has {len(cells)} cells, not {len(columns)}: {line.strip()}")
        kind_cell = cells.pop(-2) if with_kind else ""
        files_cell = cells.pop(-2) if with_files else ""
        if files_cell in EMPTY_CELLS:
            files_cell = ""
        chapter = Chapter(*cells)
        if not NN_RE.match(chapter.nn):
            raise CourseError(f"course.md, ## Outline: '{chapter.nn}' is not a chapter number such as 01")
        if not SLUG_RE.match(chapter.slug):
            raise CourseError(f"course.md, chapter {chapter.nn}: slug '{chapter.slug}' must be lowercase letters, digits and hyphens")
        if chapter.status not in STATUSES:
            raise CourseError(f"course.md, chapter {chapter.nn}: status '{chapter.status}' is not one of {', '.join(STATUSES)}")
        kind = kind_cell or "practice"
        if kind not in KINDS:
            raise CourseError(f"course.md, chapter {chapter.nn}: kind '{kind}' is not one of {', '.join(KINDS)}")
        if kind == "concept" and files_cell:
            raise CourseError(f"course.md, chapter {chapter.nn}: a concept chapter has no exercise, so its `files` cell must be empty")
        files, reason = _files(chapter.nn, files_cell)
        chapters.append(replace(chapter, files=files, files_reason=reason, kind=kind))
    return Course(chapters_dir=chapters_dir, commands=commands, chapters=chapters, pilot=_pilot(lines, chapters))


def _files(nn: str, cell: str) -> tuple[int, str]:
    """`1`, or `2: server and client`: the number of files the learner edits, and why when it is more than one."""
    if not cell:
        return 1, ""
    match = FILES_RE.match(cell)
    if not match or not 1 <= int(match.group(1)) <= FILES_MAX:
        raise CourseError(f"course.md, chapter {nn}: files '{cell}' must be 1, 2 or {FILES_MAX}, as `2: the reason` when it is more than one")
    count, reason = int(match.group(1)), (match.group(2) or "").strip()
    if count > 1 and not reason:
        raise CourseError(f"course.md, chapter {nn}: {count} files need a reason after a colon (`{count}: server and client`): without one the chapter should be split")
    return count, reason


def _pilot(lines: list[str], chapters: list[Chapter]) -> tuple[str, ...]:
    """The chapters built one at a time before the rest: `Pilot: 01–03` in the head of course.md, else the first three."""
    head = []
    for line in lines:
        if line.startswith("## "):
            break
        head.append(line)
    value = next((line.partition(":")[2].strip() for line in head if line.partition(":")[0].strip() == "Pilot"), "")
    known = [c.nn for c in chapters]
    if not value:
        return tuple(known[:PILOT_DEFAULT])
    pilot: list[str] = []
    for token in (t.strip() for t in value.split(",") if t.strip()):
        bounds = re.split(r"\s*[-\u2013\u2014]\s*", token)
        if len(bounds) == 2 and bounds[0].isdigit() and bounds[1].isdigit():
            pilot.extend(str(n).zfill(len(bounds[0])) for n in range(int(bounds[0]), int(bounds[1]) + 1))
        else:
            pilot.append(token)
    for nn in pilot:
        if nn not in known:
            raise CourseError(f"course.md, Pilot: chapter {nn} is not in the outline")
    for chapter in chapters:
        if chapter.nn not in pilot:
            continue
        for needed in re.findall(r"\d{2,3}", chapter.builds_on):
            if needed not in pilot:
                raise CourseError(f"course.md, Pilot: chapter {chapter.nn} builds on {needed}, which is not in the pilot (a pilot grows from the start)")
    return tuple(pilot)


def read(course_dir: Path) -> Course:
    path = Path(course_dir) / "course.md"
    if not path.is_file():
        raise CourseError(f"{path} does not exist")
    return parse(path.read_text(encoding="utf-8"))


def set_status(course_dir: Path, nn: str, status: str) -> None:
    """Rewrite only the status cell of chapter `nn`."""
    if status not in STATUSES:
        raise CourseError(f"status '{status}' is not one of {', '.join(STATUSES)}")
    path = Path(course_dir) / "course.md"
    course = parse(path.read_text(encoding="utf-8"))
    course.chapter(nn)
    raw = path.read_bytes().decode("utf-8")
    out = []
    for line in raw.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        cells = _cells(body) if body.strip().startswith("|") else []
        if len(cells) in {len(names) for names in COLUMN_SETS.values()} and cells[0] == nn:
            cut = body.rstrip().rstrip("|").rstrip()
            start = cut.rfind("|")
            body = f"{cut[:start]}| {status} |"
        out.append(body + line[len(line.rstrip("\r\n")):])
    path.write_text("".join(out), encoding="utf-8", newline="")


def pilot_state(course_dir: Path) -> dict:
    """Where the pilot stands: its chapters, the first one that is not `done`, and whether pattern.md says `Status: final`.
    The pilot is finished only when every pilot chapter is done and the pattern is final."""
    course = read(course_dir)
    nxt = next((nn for nn in course.pilot if course.chapter(nn).status != "done"), None)
    pattern = Path(course_dir) / "pattern.md"
    final = pattern.is_file() and re.search(r"^Status:\s*final\b", pattern.read_text(encoding="utf-8"), re.M | re.I) is not None
    return {"pilot": list(course.pilot), "next": nxt, "final": final}


def require_commands(course: Course) -> None:
    """Raise when a command is still the interview's placeholder, such as `(Step 3)`: nothing can run it."""
    names = {name: key for key, name in {**COMMAND_KEYS, **OPTIONAL_KEYS}.items()}
    for name, value in course.commands.items():
        if value.startswith("("):
            raise CourseError(f"course.md, ## Playground: '{names[name]}: {value}' is not recorded yet: write the real command (Step 3) first")


def chapter_folder(course: Course, chapter: Chapter) -> str:
    return f"{course.chapters_dir}/{chapter.folder_name}"


def chapter_command(course: Course, chapter: Chapter) -> str:
    # str.replace, not str.format: a shell variable such as ${PLAYGROUND_PORT} must pass through untouched.
    command = course.commands["chapter"]
    for key, value in (("{folder}", chapter_folder(course, chapter)), ("{nn}", chapter.nn), ("{slug}", chapter.slug)):
        command = command.replace(key, value)
    return command


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    try:
        if len(argv) == 4 and argv[1] == "--set":
            set_status(Path(argv[0]), argv[2], argv[3])
            print(f"chapter {argv[2]}: {argv[3]}")
            return 0
        if len(argv) == 2 and argv[1] == "--pilot":
            print(json.dumps(pilot_state(Path(argv[0])), ensure_ascii=False, indent=1))
            return 0
        course = read(Path(argv[0]))
    except CourseError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"chapters_dir": course.chapters_dir, "commands": course.commands, "pilot": list(course.pilot), "chapters": [asdict(c) for c in course.chapters]}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
