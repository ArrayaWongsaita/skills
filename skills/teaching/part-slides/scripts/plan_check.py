#!/usr/bin/env python3
"""Check that a Part's plan.md is finished before it is shown, and again after every edit.

    plan_check.py <work>/plan.md

It prints one `problem` line for each of these and exits 1, or prints `ok`:
- a row of the coverage tables (`must understand`, `stuck point`) that names no slide, or a slide that is not in the plan;
- a story that lists where the learner gets stuck but has no `stuck point` table;
- a slide id used twice, or a gap in the numbering of a Part's slides;
- inside a topic, a row whose phase comes before the phase of an earlier row (know, parts, example, check);
- a `watchout` row in a plan that is not approved yet (a Part approved by an earlier version keeps its rows);
- a topic with code (an `Example`, `Code` or `Output` row) whose `parts` rows are none of those, in a plan not approved yet.

It also prints a `note` line, which does not fail the check, for a row whose title, "what the text says" and notice are together over
the characters a slide may hold (320 in Thai, 440 in other languages, from the plan's `Language:`): a plan row is a summary, so
the slide may come out shorter, but a row that already says this much is most often two slides. A `Sources` row is not counted.
The check page measures the real slides after the build.

A plan with no `## Story` (an older one) is checked for its tables and numbering only.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ID_RE = re.compile(r"\b(\d+)-(\d{3})\b")
# The same numbers as the check page's template/src/check/budgets.ts (a test keeps them equal).
PROSE_MAX_THAI = 320
PROSE_MAX_OTHER = 440
PHASES = ["know", "parts", "example", "check"]
NOT_TOPICS = {"Story", "Opening", "Closing", "Coverage"}
CODE_LAYOUTS = {"example", "code", "output"}


def _sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    name = ""
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.startswith("## "):
            name = line[3:].strip()
            sections.setdefault(name, [])
        elif name:
            sections[name].append(line)
    return sections


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _tables(lines: list[str]) -> list[list[list[str]]]:
    """Each table as its rows of cells, the header first and the `---` row dropped."""
    tables: list[list[list[str]]] = []
    current: list[list[str]] = []
    for line in lines:
        if line.strip().startswith("|"):
            cells = _cells(line)
            if not all(set(cell) <= set("-: ") for cell in cells):
                current.append(cells)
        elif current:
            tables.append(current)
            current = []
    if current:
        tables.append(current)
    return tables


def _slide_rows(lines: list[str]) -> list[dict[str, str]]:
    """The rows of a section's slide tables (those whose header starts with `#`), each keyed by its header's column names."""
    rows: list[dict[str, str]] = []
    for table in _tables(lines):
        header = [cell.lower() for cell in table[0]] if table else []
        if header and header[0] == "#":
            rows.extend(dict(zip(header, row)) for row in table[1:] if ID_RE.fullmatch(row[0] if row else ""))
    return rows


def notes(text: str) -> list[str]:
    """The rows whose title and text are over the budget of a slide in the plan's language."""
    language = re.search(r"\bLanguage:\s*([A-Za-z-]+)", text)
    code = language.group(1).lower() if language else ""
    most = PROSE_MAX_THAI if code == "th" else PROSE_MAX_OTHER
    found: list[str] = []
    for name, lines in _sections(text).items():
        if name in ("Story", "Coverage"):
            continue
        for row in _slide_rows(lines):
            if row.get("layout", "").strip("` ").lower() == "sources":
                continue
            prose = re.sub(r"\s+", " ", f"{row.get('title', '')} {row.get('what the text says', '')} {row.get('notice', '')}").strip()
            if len(prose) > most:
                found.append(f"slide {row['#']}: the title and text are {len(prose)} characters, over the {most} a {code or 'non-Thai'} slide may hold; if the slide says this much, plan two slides")
    return found


def check(text: str) -> list[str]:
    sections = _sections(text)
    problems: list[str] = []
    approved = re.search(r"^Status:\s*approved", text, re.M | re.I) is not None

    for name, lines in sections.items():
        if name in NOT_TOPICS:
            continue
        before = ""
        for row in _slide_rows(lines):
            phase = row.get("phase", "").strip("` ").lower()
            if phase == "watchout" and not approved:
                problems.append(f"slide {row['#']}: there is no watchout phase; explain the behaviour (what happens when it is left out or misused) in a parts slide")
                continue
            if phase not in PHASES:
                continue
            if before and PHASES.index(phase) < PHASES.index(before):
                problems.append(f"slide {row['#']}: phase {phase} comes after {before}; the order is {', '.join(PHASES)}")
            before = phase
        coded = [row for row in _slide_rows(lines) if row.get("layout", "").strip("` ").lower() in CODE_LAYOUTS]
        parts = [row for row in _slide_rows(lines) if row.get("phase", "").strip("` ").lower() == "parts"]
        if coded and parts and not approved and not any(row in coded for row in parts):
            problems.append(f"topic {name!r}: none of its parts rows shows code; add `Example` rows, each the smallest program of one case (what a part does, or what happens when it is left out or wrong) with what it printed")

    slides: list[tuple[int, int]] = []
    for name, lines in sections.items():
        if name == "Coverage":
            continue
        for table in _tables(lines):
            if table[0] and table[0][0] == "#":
                for row in table[1:]:
                    match = ID_RE.fullmatch(row[0]) if row else None
                    if match:
                        slides.append((int(match[1]), int(match[2])))
    known = {f"{part}-{n:03d}" for part, n in slides}
    seen: set[tuple[int, int]] = set()
    for part, n in slides:
        if (part, n) in seen:
            problems.append(f"slide {part}-{n:03d} is in the plan twice")
        seen.add((part, n))
    for part in sorted({p for p, _ in slides}):
        numbers = sorted({n for p, n in slides if p == part})
        for expected, actual in zip(range(1, len(numbers) + 1), numbers):
            if actual != expected:
                problems.append(f"gap in the numbering: {part}-{expected:03d} is missing (the next slide is {part}-{actual:03d}); renumber the rows")
                break

    rows_by_kind: dict[str, list[list[str]]] = {"must understand": [], "stuck point": []}
    for table in _tables(sections.get("Coverage", [])):
        kind = table[0][0].lower() if table[0] else ""
        if kind in rows_by_kind:
            rows_by_kind[kind].extend(table[1:])
    for kind, rows in rows_by_kind.items():
        for row in rows:
            label = row[0] if row else ""
            ids = ID_RE.findall(row[1]) if len(row) > 1 else []
            if not ids:
                problems.append(f"{kind} {label!r} has no slide that answers it")
            for part, n in ids:
                if f"{int(part)}-{n}" not in known:
                    problems.append(f"{kind} {label!r} names slide {int(part)}-{n}, which is not in the plan")

    story = "\n".join(sections.get("Story", []))
    if story.strip():
        if re.search(r"where they get stuck", story, re.I) and not rows_by_kind["stuck point"]:
            problems.append("the story lists where the learner gets stuck, but the Coverage has no `stuck point` table")
    return problems


def main(argv: list[str]) -> int:
    if len(argv) != 1 or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    path = Path(argv[0])
    if not path.is_file():
        print(f"error: {path} does not exist", file=sys.stderr)
        return 2
    text = path.read_text(encoding="utf-8")
    problems = check(text)
    for problem in problems:
        print(f"problem {problem}")
    for note in notes(text):
        print(f"note {note}")
    if not problems:
        print("ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
