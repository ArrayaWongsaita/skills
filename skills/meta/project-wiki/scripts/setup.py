#!/usr/bin/env python3
"""Put a wiki for coding agents into a project, or bring its script and its block in AGENTS.md up to date.

    setup.py <project> [--name wiki] [--local]

It writes `<name>/wiki.py`, always as the skill's copy, and a block in the project's AGENTS.md. It never changes text
outside the block, and never touches a page. A later run finds the wiki by its files, so --name is for the first run.
`<name>/.gitattributes` gets two lines: git joins both sides of a merge in index.md, which wiki.py writes, and GitHub folds
the files in checked/. What an older version kept in `<name>/checked.json` moves to `<name>/checked/`.

--local keeps the wiki on this computer: `<name>/.gitignore` hides that whole folder from git. An AGENTS.md that git does
not track is hidden too, by a line in the repository's `info/exclude`. When git would show the change to AGENTS.md all the
same, the block is left out. A wiki with that .gitignore stays local on every later run.

The report is JSON on stdout: the files `created`, `updated`, `unchanged` and `removed`; `local`; `excluded`, the line in
`info/exclude`; `block_left_out`; `hidden_from_claude`, the file `by` which Claude Code does not read AGENTS.md, with the
line to `add` and the file `to` which it goes.
Exit codes: 0 done, 1 refused before anything was written, or stopped by the system (stderr says why), 2 wrong use.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "template"
sys.path.insert(0, str(TEMPLATE))
sys.dont_write_bytecode = True  # nothing new beside the template
import wiki  # noqa: E402

MARKS = {"wiki.py": "Written by the project-wiki skill", "index.md": "One line per page, written by `wiki.py`"}  # a wiki of ours
BEGIN, END = "<!-- BEGIN:project-wiki", "<!-- END:project-wiki -->"
AGENTS = "AGENTS.md"
CLAUDE_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md")
HIDE_ALL = b"*\n"  # the .gitignore of a local wiki; npm reads it too
FOR_GIT = ("index.md merge=union",  # git keeps the lines of both sides, and wiki.py sorts them out
           "checked/* linguist-generated")  # GitHub folds these files in a pull request
OLD_RECORDS = "checked.json"  # {page: {covered path: fingerprint}}, before 2027


class Refused(Exception):
    pass


def run_git(project: Path, *args: str) -> tuple[bool, str]:
    """Whether git did it, and what it printed: the answer, or the reason why not."""
    try:
        run = subprocess.run(["git", "-C", str(project), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return False, "git is not installed"
    return run.returncode == 0, (run.stderr if run.returncode else run.stdout).rstrip("\n")


def put_block(text: str, block: str) -> str:
    """The text with the block in place of an older one, or after one blank line at the end. The rest stays as it is."""
    newline = "\r\n" if "\r\n" in text else "\n"
    block = block.replace("\n", newline)
    start, end = text.find(BEGIN), text.find(END)
    if start < 0 and end < 0:
        if text and not text.endswith(newline):
            text += newline
        if text and not text.endswith(newline * 2):
            text += newline
        return text + block + newline
    if text.count(BEGIN) != 1 or text.count(END) != 1 or end < start:
        raise Refused(f"the project-wiki block in {AGENTS} is broken: it needs one BEGIN line and one END line after it")
    return text[:start] + block + text[end + len(END):]


def with_block(path: Path, name: str) -> bytes:
    """What AGENTS.md holds after the run."""
    block = (TEMPLATE / "agents-block.md").read_text(encoding="utf-8").strip().replace("{wiki}", name)
    try:
        text = path.read_bytes().decode("utf-8") if path.is_file() else ""
    except UnicodeDecodeError:
        raise Refused(f"{AGENTS} is not UTF-8 text") from None
    return put_block(text, block).encode("utf-8")


def with_lines_for_git(path: Path) -> bytes:
    """What the wiki's .gitattributes holds after the run: its own lines, and those of FOR_GIT that it does not have yet."""
    text = path.read_bytes() if path.is_file() else b""
    missing = [line.encode() + b"\n" for line in FOR_GIT if line.encode() not in text.splitlines()]
    return text + (b"\n" if missing and text and not text.endswith(b"\n") else b"") + b"".join(missing)


def old_records(path: Path) -> dict[str, dict[str, str]]:
    """What an older version knew: the fingerprints with which each page was compared."""
    try:
        known = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        return {page: {str(covered): str(print_) for covered, print_ in prints.items()} for page, prints in known.items()}
    except (ValueError, AttributeError):
        raise Refused(f"{path.parent.name}/{path.name} cannot be read: solve the merge conflict in it, or delete it and compare every "
                      "page again") from None


def hidden_from_claude(project: Path, home: Path) -> dict | None:
    """The file that keeps Claude Code from reading the project's AGENTS.md, and the line that mends it. None when there is
    none, or when a file it does read imports AGENTS.md. An import is read from the folder of the file it is in."""
    agents = (project / AGENTS).resolve()
    hiding = []
    for folder in (project, *project.parents):
        for name in CLAUDE_FILES:
            path = folder / name
            if not path.is_file() or path == home / ".claude" / "CLAUDE.md":
                continue
            imports = re.findall(r"(?:^|\s)@(\S+)", path.read_text(encoding="utf-8", errors="replace"))
            if path.resolve() == agents or any((path.parent / target).resolve() == agents for target in imports):
                return None
            hiding.append(path)
    if not hiding:
        return None
    to = hiding[0] if hiding[0].is_relative_to(project) else project / CLAUDE_FILES[0]
    return {"by": Path(os.path.relpath(hiding[0], project)).as_posix(),
            "add": "@" + Path(os.path.relpath(project / AGENTS, to.parent)).as_posix(), "to": to.relative_to(project).as_posix()}


def wiki_name(project: Path, wanted: str | None) -> str:
    """The name of the wiki's folder: the one that is there, or the wanted one when that is free."""
    ours = sorted({path.parent.name for file, mark in MARKS.items() for path in project.glob(f"*/{file}")
                   if path.is_file() and mark in path.read_text(encoding="utf-8", errors="replace")})
    if wanted is None and len(ours) > 1:
        raise Refused(f"this project has more than one wiki: {', '.join(ours)}. Name the one to use with --name")
    name = wanted or (ours[0] if ours else "wiki")
    if name in ours:
        return name
    if ours:
        raise Refused(f"the wiki of this project is in {ours[0]}/. To give it another name, rename that folder first")
    folder = project / name
    if os.path.lexists(folder) and not (folder.is_dir() and {path.name for path in folder.iterdir()} <= {".gitignore", ".gitattributes"}):
        raise Refused(f"{name} is there already and is not a wiki of this skill: choose another name with --name")
    return name


def place_in_repository(project: Path) -> str | None:
    """The project's folder in its git repository, as `app/`; empty for the repository itself, None when there is none."""
    if not any((folder / ".git").exists() for folder in (project, *project.parents)):
        return None
    done, answer = run_git(project, "rev-parse", "--show-prefix")
    if not done:
        raise Refused(f"git has to say what it would show, and it does not answer here: {answer}")
    return answer


def is_tracked(project: Path) -> bool:
    """Whether git tracks AGENTS.md, also under a name in another case (one file on macOS) or as the file that a link leads to.
    When git complains, its complaint counts as a yes."""
    names = (f":(icase){AGENTS}", f":(literal){(project / AGENTS).resolve()}")
    return any(run_git(project, "ls-files", "--", name)[1] for name in names)


def hide_agents_file(project: Path, place: str) -> list[str] | None:
    """Keep an untracked AGENTS.md out of git: the line in info/exclude that does it, if it needs one. None when it cannot
    be done, and then info/exclude is as it was."""
    def hidden() -> bool:
        return run_git(project, "check-ignore", "-q", AGENTS)[0]

    line = "/" + re.sub(r"[\\*?[\]]", r"\\\g<0>", place + AGENTS)  # git reads a line as a pattern
    exclude = project / run_git(project, "rev-parse", "--git-path", "info/exclude")[1]
    before = exclude.read_bytes() if exclude.is_file() else None
    text = before or b""
    if hidden():
        return [line] if line.encode("utf-8") in text.splitlines() else []
    try:
        exclude.parent.mkdir(exist_ok=True)
        exclude.write_bytes(text + (b"" if not text or text.endswith(b"\n") else b"\n") + line.encode("utf-8") + b"\n")
    except OSError:
        return None
    if hidden():
        return [line]
    if before is None:  # a .gitignore of the project takes the file back in
        exclude.unlink()
    else:
        exclude.write_bytes(before)
    return None


def set_up(project: Path, wanted: str | None, local: bool) -> dict:
    name = wiki_name(project, wanted)
    ignore = project / name / ".gitignore"
    local = local or (ignore.is_file() and ignore.read_bytes().split() == HIDE_ALL.split())
    if not (project / AGENTS).resolve().is_relative_to(project):
        raise Refused(f"{AGENTS} is a link to a file outside the project, and the block fits this project only. "
                      f"Give the project an {AGENTS} of its own first")
    place = place_in_repository(project) if local else None
    if place is not None and run_git(project, "ls-files", "--", f":(literal){name}")[1]:
        raise Refused(f"git tracks files in {name}/, so the wiki cannot stay on this computer only. Take them out of git first, "
                      f"or share the wiki: without --local, and without {name}/.gitignore")

    known = old_records(project / name / OLD_RECORDS)
    left_out, excluded = place is not None and is_tracked(project), []
    agents_text = b"" if left_out else with_block(project / AGENTS, name)
    if place is not None and not left_out:
        excluded = hide_agents_file(project, place)
        left_out = excluded is None

    # In this order, so that a run that is stopped leaves neither a visible page nor a block without its script.
    files = {f"{name}/.gitignore": HIDE_ALL} if local else {f"{name}/.gitattributes": with_lines_for_git(project / name / ".gitattributes")}
    files[f"{name}/wiki.py"] = (TEMPLATE / "wiki.py").read_bytes()
    if not left_out:
        files[AGENTS] = agents_text
    report = {"created": [], "updated": [], "unchanged": [], "removed": []}
    for file, content in files.items():
        path = project / file
        before = path.read_bytes() if path.is_file() else None
        report["created" if before is None else "unchanged" if before == content else "updated"].append(file)
        if before != content:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(content)
    for page, prints in known.items():
        if wiki.PAGE_NAME.fullmatch(page) and (project / name / f"{page}.md").is_file():
            wiki.write_record(project / name, page, prints, beside=True)  # a branch that is merged late brings older ones
    if (project / name / OLD_RECORDS).is_file():
        (project / name / OLD_RECORDS).unlink()
        report["removed"].append(f"{name}/{OLD_RECORDS}")
    return {**{kind: sorted(names) for kind, names in report.items()}, "local": local, "excluded": excluded or [],
            "block_left_out": left_out, "hidden_from_claude": None if left_out else hidden_from_claude(project, Path.home())}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="setup.py", description="Put a wiki for coding agents into a project, or bring it up to date.")
    parser.add_argument("project", type=Path)
    parser.add_argument("--name", help="the wiki's folder, for the first run (default: wiki)")
    parser.add_argument("--local", action="store_true", help="keep the wiki on this computer, out of git")
    args = parser.parse_args(argv)
    if not args.project.is_dir():
        parser.error(f"no folder {args.project}")
    if args.name is not None and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.name):
        parser.error("--name takes the name of one folder: letters, digits, dots, dashes and underscores")
    try:
        report = set_up(args.project.resolve(), args.name, args.local)
    except (Refused, OSError) as reason:
        print(reason, file=sys.stderr)
        return 1
    print(json.dumps(report, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
