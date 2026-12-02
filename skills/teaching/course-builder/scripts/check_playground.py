#!/usr/bin/env python3
"""Check a course's playground repo against the exercise convention, whatever its stack.

    check_playground.py <course_dir> [--chapter NN] [--no-run] [--save-output DIR]

It checks each built chapter (status pilot, building, review or done in course.md), or only --chapter:
- the tree of each branch: a folder per chapter, an exercise file with as many `แนวทาง:` hints and `👉` lines as it
  has numbered exercises on `main`, no `👉` left on `solutions`, and a README that names every chapter;
- unless --no-run, the commands recorded in course.md: install, the setup check on `main`, and the chapter's run on
  both branches. Each branch is checked out in a temporary worktree, so the user's checkout is never switched.

It prints one line per finding and exits 1 if there is any (an `uncommitted` note alone does not fail), else prints
`ok`. With --save-output, each chapter run's output is written to DIR/<NN>-<branch>.txt for the slides.
"""

from __future__ import annotations

import argparse
import os
import re
import signal
import socket
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent))

import course_md  # noqa: E402
from course_md import BUILT, Course, CourseError  # noqa: E402

EXERCISE_RE = re.compile(r"ข้อ\s*(\d+)\s*:")
HINT = "แนวทาง:"
MARKER = "👉"
BRANCHES = ("main", "solutions")
NOTES = {"uncommitted", "concept-skipped"}
# README commands that fail in a learner's clone: a fresh clone has only `origin/solutions`, and a switch is refused
# while an exercise file has edits.
LOCAL_SOLUTIONS_RE = re.compile(r"git[ \t]+(?:show[ \t]+solutions:|diff(?:[ \t]+[^\s`]+)*?[ \t]+solutions\b)")
SWITCH_RE = re.compile(r"git[ \t]+(?:switch|checkout)[ \t]+solutions\b")
PLAYGROUND_STANDIN = "~/playground"  # what a run shows in place of the worktree it ran in
TAIL_LINES = 80  # enough for one wrong answer per exercise of a chapter


@dataclass(frozen=True)
class Finding:
    kind: str
    chapter: str | None
    branch: str | None
    detail: str

    def line(self) -> str:
        return f"{self.kind} {self.chapter or '-'} {self.branch or '-'}: {self.detail}"


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")


def exercise_shape(text: str) -> tuple[int, int, int]:
    """(numbered exercises, hints, markers) in an exercise file."""
    text = text.replace("\r\n", "\n")
    return len(set(EXERCISE_RE.findall(text))), text.count(HINT), text.count(MARKER)


def _by_exercise(text: str) -> dict[str, list[str]]:
    """The lines of an exercise file, grouped under the `ข้อ N:` that opens each exercise."""
    groups: dict[str, list[str]] = {}
    current = None
    for line in text.splitlines():
        match = EXERCISE_RE.search(line)
        if match:
            current = match.group(1)
        if current is not None:
            groups.setdefault(current, []).append(line)
    return groups


def hint_answers(main_text: str, solved_text: str) -> list[str]:
    """The exercises whose hint on main holds their whole answer, every line the solution adds: a hint is a
    direction, never the code to write. Naming a function the answer also uses is a direction, and passes."""
    solved = _by_exercise(solved_text)
    found = []
    for number, lines in _by_exercise(main_text).items():
        hints = [line.split(HINT, 1)[1].strip() for line in lines if HINT in line]
        on_main = {line.strip() for line in lines}
        answer = [line.strip() for line in solved.get(number, []) if len(line.strip()) >= 2 and line.strip() not in on_main and any(ch.isalnum() for ch in line)]
        if hints and answer and all(any(re.search(rf"(?<!\w){re.escape(part)}(?!\w)", hint) for hint in hints) for part in answer):
            found.append(f"ข้อ {number}: `{HINT} {hints[0]}` holds the whole answer ({'; '.join(answer)})")
    return found


MIN_COPIED_LINES = 3  # a one-line answer always looks like the example it applies; only a longer copy says something
SHAPE_RE = re.compile(r"[A-Za-z_$][\w$]*(?=\s*\()|\b(?:const|let|var|await|return|if|else|for|function|async|new|class|throw)\b")


def _shape(line: str) -> tuple[str, ...]:
    """What a line does, not what it is about: the names it calls and its keywords, in order. `res.end(JSON.stringify({ a: 1 }))`
    and `res.end(JSON.stringify({ b: 2, c: 3 }))` have the same shape. A comment counts too: a header that quotes a line shows it."""
    return tuple(SHAPE_RE.findall(line.strip().removeprefix("//")))


def copies_example(main_text: str, solved_text: str) -> str | None:
    """A sentence when every line the solution adds under an exercise has the shape of a line of the file's header or worked
    example (above the first exercise), else None: the exercise then only repeats the example with other values. A note for
    the review, not a failure, and only for an answer of three or more lines: applying the idea to one new case is how a worked example is used."""
    main_text = main_text.replace("\r\n", "\n")
    first = EXERCISE_RE.search(main_text)
    if first is None:
        return None
    example = {_shape(line) for line in main_text[: first.start()].splitlines()} - {()}
    solved = _by_exercise(solved_text.replace("\r\n", "\n"))
    copied = []
    for number, lines in _by_exercise(main_text).items():
        on_main = {line.strip() for line in lines}
        added = [_shape(line) for line in solved.get(number, []) if line.strip() and line.strip() not in on_main and not line.strip().startswith("//")]
        added = [shape for shape in added if shape]
        if len(added) >= MIN_COPIED_LINES and all(shape in example for shape in added):
            copied.append(number)
    if not copied:
        return None
    return f"ข้อ {', '.join(copied)}: every line of the answer has the shape of a line of the worked example above it, so the exercise may only repeat the example with other values; confirm that is deliberate, or ask for something the example does not show"


def exercise_file(folder: Path) -> Path | None:
    """The file of a chapter that holds its numbered exercises; copies in a dot-folder such as .solutions/ are not it.
    A file with hints wins over one that only names the exercises (given tests called `ข้อ 1: …`)."""
    named = [p for p in sorted(p for p in folder.rglob("*") if p.is_file() and not any(part.startswith(".") for part in p.relative_to(folder).parts[:-1]))
             if EXERCISE_RE.search(_text(p))]
    return next((p for p in named if HINT in _text(p)), named[0] if named else None)


def learner_files(folder: Path) -> list[Path]:
    """The files a learner meets in a chapter folder: not dot-files, and nothing inside a dot-folder such as `.solutions/`."""
    return sorted(p for p in folder.rglob("*") if p.is_file() and not any(part.startswith(".") for part in p.relative_to(folder).parts))


def edited_files(folder: Path) -> list[Path]:
    """The files the learner edits: those with a `👉` line. The others in the folder are given (the other side of a
    server and client, a page that shows the result, the checks) and are not counted against the row's `files`."""
    return [p for p in learner_files(folder) if MARKER in _text(p)]


def given_files(folder: Path) -> list[Path]:
    edited = set(edited_files(folder))
    return [p for p in learner_files(folder) if p not in edited]


def _checked(course: Course, only: str | None) -> list[course_md.Chapter]:
    """The chapters with a folder and an exercise to check: a `concept` chapter has slides only, so it is never one."""
    if only is not None:
        return [chapter for chapter in [course.chapter(only)] if chapter.kind == "practice"]
    return [chapter for chapter in course.practice() if chapter.status in BUILT]


def _names(text: str, name: str) -> bool:
    """`name` appears as a whole folder name: `01-intro` is not found inside `101-intro`."""
    return re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text) is not None


def check_tree(root: Path, course: Course, branch: str, only: str | None = None, readme_sections: bool = False) -> list[Finding]:
    """The shape of one branch's tree. A whole check skips a `building` chapter not applied yet; the README must name
    every built chapter even in a one-chapter check, since a unit may bring its own README; with readme_sections it
    must also give the setup check and say where the answers are."""
    found: list[Finding] = []
    chapters = _checked(course, only)
    for chapter in chapters:
        folder = root / course.chapters_dir / chapter.folder_name
        if not folder.is_dir() and only is None and chapter.status in ("building", "pilot"):
            continue
        if not folder.is_dir():
            found.append(Finding("missing-folder", chapter.nn, branch, f"{course.chapters_dir}/{chapter.folder_name} does not exist"))
            continue
        exercise = exercise_file(folder)
        if exercise is None:
            found.append(Finding("no-exercise", chapter.nn, branch, f"no file in {course.chapters_dir}/{chapter.folder_name} has numbered exercises (ข้อ 1: …)"))
            continue
        exercises, hints, markers = exercise_shape(_text(exercise))
        name = exercise.relative_to(root).as_posix()
        if branch == "main":
            files = edited_files(folder)
            if len(files) > chapter.files:
                listed = ", ".join(p.relative_to(folder).as_posix() for p in files)
                found.append(Finding("too-many-files", chapter.nn, branch, f"{course.chapters_dir}/{chapter.folder_name}: the learner edits {len(files)} files ({listed}) but its row allows {chapter.files}: give one of them ready-made and move its exercise to another chapter (one file edited per chapter), or declare the reason in the row's `files`"))
        if branch == "main" and not (exercises >= 1 and hints == exercises and markers == exercises):
            found.append(Finding("exercise-shape", chapter.nn, branch, f"{name}: {exercises} exercises, {hints} hints, {markers} markers; each exercise needs one {HINT} and one {MARKER}"))
        if branch == "solutions" and markers:
            found.append(Finding("leftover-marker", chapter.nn, branch, f"{name} still has {markers} {MARKER} line(s): the solution is not written there"))
    readme = root / "README.md"
    text = _text(readme) if readme.is_file() else ""
    named = [c for c in course.chapters if c.status in BUILT or c in chapters]
    missing = [chapter.folder_name for chapter in named if not _names(text, chapter.folder_name)]
    if missing:
        found.append(Finding("readme", None, branch, f"README.md does not name {', '.join(missing)}"))
    if readme_sections:
        if course.commands["setup"] not in text:
            found.append(Finding("readme", None, branch, f"README.md does not give the setup check `{course.commands['setup']}`"))
        if "solutions" not in text:
            found.append(Finding("readme", None, branch, "README.md does not say the answers are on the `solutions` branch"))
        found.extend(Finding("readme", None, branch, detail) for detail in answer_command_problems(text))
        if branch == "main" and MARKER not in text and any(given_files(root / course.chapters_dir / chapter.folder_name) for chapter in named if (root / course.chapters_dir / chapter.folder_name).is_dir()):
            found.append(Finding("readme", None, branch, f"README.md does not say which file to edit: chapters hold given files beside the one the learner edits, so explain that the file to edit is the one with a {MARKER} line"))
    return found


def answer_command_problems(readme: str) -> list[str]:
    """The README's ways to see an answer that fail in a learner's clone with work in progress."""
    problems = []
    for match in LOCAL_SOLUTIONS_RE.finditer(readme):
        problems.append(f"README.md gives `{match.group(0)}`, which a fresh clone cannot run: use origin/solutions")
    if SWITCH_RE.search(readme) and "stash" not in readme:
        problems.append(f"README.md gives `{SWITCH_RE.search(readme).group(0)}` with no `git stash` first: it is refused once an exercise file has edits")
    return problems


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


@contextmanager
def worktree(repo: Path, branch: str) -> Iterator[Path]:
    """A temporary checkout of `branch`, removed afterwards: the user's own checkout is never switched."""
    holder = Path(tempfile.mkdtemp(prefix="playground-"))
    path = holder / branch
    result = _git(repo, "worktree", "add", "--detach", str(path), branch)
    if result.returncode != 0:
        raise CourseError(f"cannot check out {branch}: {result.stderr.strip()}")
    try:
        yield path
    finally:
        _git(repo, "worktree", "remove", "--force", str(path))
        _git(repo, "worktree", "prune")
        subprocess.run(["rm", "-rf", str(holder)])


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def run(cmd: str, cwd: Path, timeout: int = 900) -> tuple[int, str]:
    """Run a playground command. PLAYGROUND_PORT is a free port of its own, so two checks at once never share a dev server."""
    env = {**os.environ, "PLAYGROUND_PORT": str(free_port())}
    # Its own process group, so a timeout also stops what the shell started (a dev server keeps its port otherwise).
    proc = subprocess.Popen(cmd, cwd=cwd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, start_new_session=True)
    try:
        output, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.communicate()
        return 124, f"timed out after {timeout} s: {cmd}"
    return proc.returncode, output or ""


def _clean(output: str, tree: Path) -> str:
    """The run's output with the temporary worktree's path shown as `~/playground`: it changes every run and means
    nothing on a slide, and a stand-in that stays absolute keeps an absolute path (`pwd`'s answer) absolute."""
    for path in sorted({str(tree.resolve()), str(tree)}, key=len, reverse=True):
        output = output.replace(path, PLAYGROUND_STANDIN)
    return output


def _tail(output: str) -> str:
    lines = output.rstrip().splitlines()
    if len(lines) <= TAIL_LINES:
        return "\n".join(lines)
    return f"({len(lines) - TAIL_LINES} earlier lines cut; --save-output keeps the whole run)\n" + "\n".join(lines[-TAIL_LINES:])


def run_chapter(tree: Path, course: Course, chapter: course_md.Chapter, branch: str, save_output: Path | None = None) -> list[Finding]:
    code, output = run(course_md.chapter_command(course, chapter), tree)
    output = _clean(output, tree)
    if save_output is not None:
        save_output.mkdir(parents=True, exist_ok=True)
        (save_output / f"{chapter.nn}-{branch}.txt").write_text(output, encoding="utf-8")
    if code != 0:
        return [Finding("run-failed", chapter.nn, branch, f"`{course_md.chapter_command(course, chapter)}` exited {code}:\n{_tail(output)}")]
    if branch == "main":
        exercise = exercise_file(tree / course.chapters_dir / chapter.folder_name)
        numbers = set(EXERCISE_RE.findall(_text(exercise))) if exercise else set()
        named = {int(n) for n in re.findall(r"ข้อ[\s_]*(\d+)", output)}  # `ข้อ 1`, `ข้อ_01` and `ข้อ1ยัง…` all name exercise 1
        if numbers and not any(int(number) in named for number in numbers):
            return [Finding("run-names-no-exercise", chapter.nn, branch, f"the run of `{course_md.chapter_command(course, chapter)}` names none of the chapter's exercises (ข้อ {', ข้อ '.join(sorted(numbers, key=int))}): the learner must see which exercises are still to do, by name (playground.md, The run names every exercise)")]
    return []


def check_branch_tree(tree: Path, course: Course, branch: str, chapter: str | None, run_commands: bool, save_output: Path | None, others: bool = False) -> list[Finding]:
    """Everything check() does for one branch, on a tree that is already checked out. With `others`, a one-chapter
    check also runs every other built chapter and `Run all`, without saving their output."""
    found = check_tree(tree, course, branch, only=chapter, readme_sections=chapter is None)
    if not run_commands:
        return found
    code, output = run(course.commands["install"], tree)
    if code != 0:
        return found + [Finding("run-failed", None, branch, f"`{course.commands['install']}` exited {code}:\n{_tail(output)}")]
    if branch == "main":
        code, output = run(course.commands["setup"], tree)
        if code != 0:
            found.append(Finding("run-failed", None, branch, f"`{course.commands['setup']}` exited {code}:\n{_tail(output)}"))
    for each in _checked(course, chapter):
        if (tree / course.chapters_dir / each.folder_name).is_dir():
            found.extend(run_chapter(tree, course, each, branch, save_output))
    if chapter is not None and others:
        for each in _checked(course, None):
            if each.nn != chapter and (tree / course.chapters_dir / each.folder_name).is_dir():
                found.extend(run_chapter(tree, course, each, branch))
    root = tree / course.chapters_dir
    has_chapter = root.is_dir() and any(entry.is_dir() and not entry.name.startswith(".") for entry in root.iterdir())
    if (chapter is None or others) and course.commands.get("all") and has_chapter:  # with no chapter yet there is nothing to run: a test tool may exit 5 ("no tests ran")
        code, output = run(course.commands["all"], tree)
        if code != 0:
            found.append(Finding("run-failed", None, branch, f"`{course.commands['all']}` exited {code}:\n{_tail(_clean(output, tree))}"))
    return found


def check(course_dir: Path, chapter: str | None = None, run_commands: bool = True, save_output: Path | None = None) -> list[Finding]:
    course = course_md.read(course_dir)
    course_md.require_commands(course)
    if chapter is not None and course.chapter(chapter).kind == "concept":
        return [Finding("concept-skipped", chapter, None, "a concept chapter has slides only: there is no folder, exercise or run to check")]
    repo = Path(course_dir) / "playground"
    if not (repo / ".git").exists():
        raise CourseError(f"{repo} is not a git repository: run init_playground.py first")
    found: list[Finding] = []
    if _git(repo, "rev-parse", "--verify", "--quiet", "refs/heads/solutions").returncode != 0:
        return [Finding("no-solutions-branch", None, None, "the playground has no `solutions` branch")]
    for branch in BRANCHES:
        with worktree(repo, branch) as tree:
            found.extend(check_branch_tree(tree, course, branch, chapter, run_commands, save_output))
    if _git(repo, "status", "--porcelain").stdout.strip():
        found.append(Finding("uncommitted", None, None, "the playground has uncommitted changes; they were not checked (only committed branches are)"))
    return found


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Check a course's playground repo against the exercise convention.")
    parser.add_argument("course_dir", type=Path)
    parser.add_argument("--chapter", help="check only this chapter, such as 03")
    parser.add_argument("--no-run", action="store_true", help="check the structure only, run no command")
    parser.add_argument("--save-output", type=Path, help="write each chapter run's output to DIR/<NN>-<branch>.txt")
    args = parser.parse_args(argv)
    try:
        found = check(args.course_dir, args.chapter, not args.no_run, args.save_output)
    except CourseError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    for finding in found:
        print(finding.line())
    if not found:
        print("ok")
    return 1 if any(f.kind not in NOTES for f in found) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
