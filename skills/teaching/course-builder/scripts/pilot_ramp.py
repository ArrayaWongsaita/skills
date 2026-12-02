#!/usr/bin/env python3
"""Show how hard each pilot chapter is, side by side, so a jump is seen without opening every file.

    pilot_ramp.py <course_dir>

One row per pilot chapter built so far (the `Pilot:` chapters of course.md): the ideas its row practises (a rough count of
the comma-separated items), its exercises, the files the learner edits (and the files given beside them) and their lines, and its slides, all read from the files:
the chapter's unit (units/<NN>/main, else the playground) and its Part's slide file. A column that grows by more than half
and by at least 2 over the chapter before it is marked ▲ and named under the table.

The table is the first half of the review of a pilot chapter: what only a person can judge (what the chapter uses that no
earlier chapter taught, whether the new idea is one idea) is written under it by whoever reviews.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import course_md  # noqa: E402
from check_playground import _text, edited_files, exercise_file, exercise_shape, given_files  # noqa: E402
from course_md import CourseError  # noqa: E402

COLUMNS = ("ideas", "exercises", "files", "lines", "slides")
MIN_SHARED = 8  # identical lines (not blank, comment or import) in two chapters' checks: more than the import of a helper


def _folder(course_dir: Path, course: course_md.Course, chapter: course_md.Chapter) -> Path | None:
    name = course_md.chapter_folder(course, chapter)
    for base in (course_dir / "units" / chapter.nn / "main", course_dir / "playground"):
        if (base / name).is_dir():
            return base / name
    return None


def _slides(course_dir: Path, chapter: course_md.Chapter) -> int:
    path = course_dir / "web" / "src" / "parts" / f"part-{chapter.nn}.tsx"
    if not path.is_file():
        return 0
    return len(set(re.findall(rf"""id=["']{int(chapter.nn)}-\d{{3}}["']""", path.read_text(encoding="utf-8"))))


IDEA_SPLIT = re.compile(r"[,;·]|\sand\s")  # a Thai joining word (แล้ว, และ) does not split: "อ่านตารางแล้วตอบ" is one action


UNSEPARATED_WORDS = 5  # a cell this long with no separator is probably several ideas run together


def count_ideas(practises: str) -> int:
    """How many ideas a row's `practises` lists: split on commas, semicolons, `·` and " and ", never on plain spaces or Thai joining words
    (a Thai phrase has spaces inside one idea, and one sequential action can hold a แล้ว)."""
    return len([part for part in IDEA_SPLIT.split(practises) if part.strip()])


def ramp(course_dir: Path) -> list[dict]:
    course = course_md.read(course_dir)
    rows = []
    for nn in course.pilot:
        chapter = course.chapter(nn)
        if chapter.kind == "concept":
            continue
        folder = _folder(Path(course_dir), course, chapter)
        if folder is None:
            continue
        exercise = exercise_file(folder)
        files = edited_files(folder)
        rows.append({
            "nn": nn,
            "title": chapter.title,
            "ideas": count_ideas(chapter.practises),
            "exercises": exercise_shape(_text(exercise))[0] if exercise else 0,
            "files": len(files),
            "given": len(given_files(folder)),
            "lines": sum(len(_text(p).splitlines()) for p in files),
            "slides": _slides(Path(course_dir), chapter),
        })
    return rows


def shared_check_lines(course_dir: Path) -> list[tuple[int, list[str]]]:
    """Pairs of pilot chapters whose check files hold the same lines, as (count, [chapter numbers]). Check files are the
    `*.check.*` files of a chapter's unit (or the playground). Lines that are blank, a comment or an import do not count:
    importing a shared helper is what the skeleton is for, and copying its body is what this finds."""
    course = course_md.read(course_dir)
    lines_of: dict[str, set[str]] = {}
    for nn in course.pilot:
        chapter = course.chapter(nn)
        found: set[str] = set()
        for base in (Path(course_dir) / "units" / nn / "main", Path(course_dir) / "playground"):
            for path in sorted(base.rglob("*.check.*")) if base.is_dir() else []:
                if path.name.startswith(f"{nn}-") or path.name.startswith(f"{nn}."):
                    for line in _text(path).splitlines():
                        text = line.strip()
                        if len(text) >= 12 and not text.startswith(("//", "import ", "export {", "*", "/*")):
                            found.add(text)
        if found:
            lines_of[nn] = found
    pairs = []
    numbers = sorted(lines_of)
    for i, first in enumerate(numbers):
        for second in numbers[i + 1:]:
            count = len(lines_of[first] & lines_of[second])
            if count >= MIN_SHARED:
                pairs.append((count, [first, second]))
    return sorted(pairs, reverse=True)


def jumps(rows: list[dict]) -> list[tuple[str, str, int, int]]:
    found = []
    for before, row in zip(rows, rows[1:]):
        for column in COLUMNS:
            if row[column] > before[column] * 1.5 and row[column] - before[column] >= 2:
                found.append((row["nn"], column, before[column], row[column]))
    return found


def report(course_dir: Path) -> str:
    course = course_md.read(course_dir)
    rows = ramp(course_dir)
    marked = {(nn, column) for nn, column, _, _ in jumps(rows)}
    out = ["| chapter | title | ideas practised | exercises | files edited | files given | lines edited | slides |", "|---|---|---|---|---|---|---|---|"]
    for row in rows:
        cells = [f"{row[c]}{' ▲' if (row['nn'], c) in marked else ''}" for c in ("ideas", "exercises", "files")] + [str(row["given"])] + [f"{row[c]}{' ▲' if (row['nn'], c) in marked else ''}" for c in ("lines", "slides")]
        out.append(f"| {row['nn']} | {row['title']} | " + " | ".join(cells) + " |")
    for nn, column, old, new in jumps(rows):
        out.append(f"\nchapter {nn} jumps in {column}: {old} → {new}")
    for count, numbers in shared_check_lines(course_dir):
        out.append(f"\nchapters {' and '.join(numbers)} hold {count} identical lines in their checks: move them to the skeleton (`apply_unit.py <course_dir> skeleton`) before the waves, so a wave worker uses them and does not copy them")
    for chapter in course.practice():
        words = len(chapter.practises.split())
        if words >= UNSEPARATED_WORDS and count_ideas(chapter.practises) == 1:
            out.append(f"\nchapter {chapter.nn}: `practises` is {words} words with no separator, so it counts as one idea: separate the ideas with a comma or `·` (`outline.md`)")
    concept = [nn for nn in course.pilot if course.chapter(nn).kind == "concept"]
    if concept:
        out.append(f"\nconcept chapters skipped: {', '.join(concept)}")
    missing = [nn for nn in course.pilot if nn not in {r["nn"] for r in rows} and nn not in concept]
    if missing:
        out.append(f"\nnot built yet: {', '.join(missing)}")
    return "\n".join(out)


def main(argv: list[str]) -> int:
    if len(argv) != 1 or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    try:
        print(report(Path(argv[0])))
    except CourseError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
