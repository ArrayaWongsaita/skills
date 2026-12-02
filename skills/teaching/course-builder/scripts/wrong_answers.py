#!/usr/bin/env python3
"""Try a chapter's wrong answers: each one must make the chapter's run fail.

    wrong_answers.py <course_dir> <NN> [--save-output DIR]

A worker, and the foreman, write a chapter's wrong answers into <course_dir>/units/<NN>/wrong/<name>/: one folder per
wrong answer, holding the files that replace the unit's files on `main`, with paths from the playground's root (usually
just the exercise file with one exercise answered the wrong way). The name says what is wrong (`let-instead-of-const`,
`loose-equals`, `typed-true`). The script puts the unit's `main` into a temporary worktree (the chapter need not be
applied yet), tries each wrong answer there and runs the chapter's command. A run that exits 0 means the check lets a
wrong answer through: that is a problem. It also needs at least one wrong answer per exercise, since a check nobody has
tried to fool proves little. The output of each run is saved in <course_dir>/units/<NN>/wrong-runs/<name>.txt (or DIR),
for a person to read: it must say, in the learner's words, which exercise and what was wrong.

It changes nothing in the playground and never touches the learner-facing files of the unit.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import course_md  # noqa: E402
from apply_unit import RUN_LEFTOVERS, _copy_unit  # noqa: E402
from check_playground import _clean, _tail, _text, exercise_file, exercise_shape, run, worktree  # noqa: E402
from course_md import CourseError  # noqa: E402


CONCEPT_NOTE = "concept chapter"  # the first words of the line a concept chapter prints instead of `ok`
MIN_WRONG = 3  # with one exercise per chapter "one per exercise" asks for one: the classic mistakes need more


class WrongAnswersError(Exception):
    pass


def _plural(count: int, word: str) -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


def check(course_dir: Path, nn: str, save_output: Path | None = None) -> tuple[list[str], list[str]]:
    """(one line per wrong answer tried, the problems). Raises WrongAnswersError when nothing can be tried."""
    course_dir = Path(course_dir)
    try:
        course = course_md.read(course_dir)
        course_md.require_commands(course)
        chapter = course.chapter(nn)
    except CourseError as error:
        raise WrongAnswersError(str(error)) from error
    if chapter.kind == "concept":
        return [f"{CONCEPT_NOTE} {nn}: it has no exercise, so there are no wrong answers to try"], []
    unit = course_dir / "units" / nn / "main"
    if not unit.is_dir():
        raise WrongAnswersError(f"units/{nn}/main does not exist: the worker writes the chapter's files there")
    folder = course_md.chapter_folder(course, chapter)
    exercise = exercise_file(unit / folder)
    if exercise is None:
        raise WrongAnswersError(f"no file in units/{nn}/main/{folder} has numbered exercises (ข้อ 1: …)")
    exercises = exercise_shape(_text(exercise))[0]
    wrong_root = course_dir / "units" / nn / "wrong"
    names = sorted(p.name for p in wrong_root.iterdir() if p.is_dir()) if wrong_root.is_dir() else []
    out = save_output if save_output is not None else course_dir / "units" / nn / "wrong-runs"
    lines: list[str] = []
    problems: list[str] = []
    need = max(exercises, MIN_WRONG)
    if len(names) < need:
        problems.append(f"chapter {nn} has {_plural(exercises, 'exercise')} but {_plural(len(names), 'wrong answer')} in units/{nn}/wrong/: write at least {need} (one per exercise, and at least {MIN_WRONG}), including the classic mistakes of the subject, a mistyped name and a syntax error")
    if not names:
        return lines, problems

    out.mkdir(parents=True, exist_ok=True)
    with worktree(course_dir / "playground", "main") as tree:
        _copy_unit(unit, tree, folder)
        code, output = run(course.commands["install"], tree)
        if code != 0:
            raise WrongAnswersError(f"`{course.commands['install']}` exited {code}:\n{_tail(output)}")
        for name in names:
            shutil.copytree(wrong_root / name, tree, dirs_exist_ok=True, ignore=RUN_LEFTOVERS)
            code, output = run(course_md.chapter_command(course, chapter), tree)
            (out / f"{name}.txt").write_text(_clean(output, tree), encoding="utf-8")
            _copy_unit(unit, tree, folder)
            if code == 0:
                problems.append(f"{name}: passes the chapter's run (exit 0): the check does not catch it")
            else:
                lines.append(f"ok {name}: fails (exit {code}), output in {out / (name + '.txt')}")
    return lines, problems


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("course_dir")
    parser.add_argument("nn")
    parser.add_argument("--save-output", default=None)
    args = parser.parse_args(argv)
    try:
        lines, problems = check(Path(args.course_dir), args.nn, Path(args.save_output) if args.save_output else None)
    except WrongAnswersError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    for line in lines:
        print(line)
    for problem in problems:
        print(f"problem {problem}")
    if not problems and not any(line.startswith(CONCEPT_NOTE) for line in lines):
        print(f"ok: every wrong answer of chapter {args.nn} fails")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
