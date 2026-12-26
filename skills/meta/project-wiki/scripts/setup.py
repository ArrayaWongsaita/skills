#!/usr/bin/env python3
"""Put a wiki for coding agents into a project, or bring its script and its block in AGENTS.md up to date.

    setup.py <project> [--name wiki] [--local]

It writes `<name>/wiki.py`, always as the skill's copy, and a block in the project's AGENTS.md. It never changes text
outside the block, and never touches a page. A later run finds the wiki by its script, so --name is for the first run.
--local keeps the wiki out of git through `info/exclude`, and AGENTS.md too when git does not track it. When git tracks
AGENTS.md, the block is left out. A project that was set up with --local stays local until those lines are removed.

The report is JSON on stdout: the files `created`, `updated` and `unchanged`; `excluded`, the lines in `info/exclude`;
`hidden_from_claude`, a CLAUDE.md that keeps Claude Code from reading AGENTS.md; `block_left_out`.
Exit codes: 0 done, 1 refused and nothing written (stderr says why), 2 wrong use.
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
MARK = "Written by the project-wiki skill"  # in the script's first line: tells it from another wiki.py
BEGIN, END = "<!-- BEGIN:project-wiki", "<!-- END:project-wiki -->"
AGENTS = "AGENTS.md"
CLAUDE_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md")


class Refused(Exception):
    pass


def git(project: Path, *args: str) -> str | None:
    """What git prints; None when it fails, or when there is no git or no repository."""
    try:
        run = subprocess.run(["git", "-C", str(project), *args], capture_output=True, text=True, encoding="utf-8")
    except FileNotFoundError:
        return None
    return run.stdout.rstrip("\n") if run.returncode == 0 else None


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


def hidden_from_claude(project: Path, home: Path) -> str | None:
    """The file that keeps Claude Code from reading the project's AGENTS.md. None when there is none, or when a file it
    does read imports AGENTS.md."""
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
    return Path(os.path.relpath(hiding[0], project)).as_posix() if hiding else None


def wiki_name(project: Path, wanted: str | None) -> str:
    """The name of the wiki's folder: the one that is there, or the wanted one when that is free."""
    ours = sorted(path.parent.name for path in project.glob("*/wiki.py")
                  if MARK in path.read_text(encoding="utf-8", errors="replace"))
    if wanted is None and len(ours) > 1:
        raise Refused(f"this project has more than one wiki: {', '.join(ours)}. Name the one to use with --name")
    name = wanted or (ours[0] if ours else "wiki")
    if name in ours:
        return name
    if ours:
        raise Refused(f"the wiki of this project is in {ours[0]}/. To give it another name, rename that folder first")
    folder = project / name
    if os.path.lexists(folder) and not (folder.is_dir() and not any(folder.iterdir())):
        raise Refused(f"{name} is there already and is not a wiki of this skill: choose another name with --name")
    return name


def set_up(project: Path, wanted: str | None, local: bool) -> dict:
    name = wiki_name(project, wanted)
    prefix = git(project, "rev-parse", "--show-prefix")
    exclude, lines = None, []
    if prefix is not None:
        exclude = Path(git(project, "rev-parse", "--path-format=absolute", "--git-common-dir"), "info", "exclude")
        lines = exclude.read_text(encoding="utf-8").splitlines() if exclude.is_file() else []
    local = local or f"/{prefix}{name}/" in lines
    if local and git(project, "ls-files", "--", name):
        raise Refused(f"git tracks {name}/, so it cannot be local. Take it out of git first, or leave out --local")
    left_out = local and bool(git(project, "ls-files", "--", AGENTS))

    files = {}
    if not left_out:
        path = project / AGENTS
        block = (TEMPLATE / "agents-block.md").read_text(encoding="utf-8").strip().replace("{wiki}", name)
        try:
            text = path.read_bytes().decode("utf-8") if path.is_file() else ""
        except UnicodeDecodeError:
            raise Refused(f"{AGENTS} is not UTF-8 text") from None
        files[AGENTS] = put_block(text, block).encode("utf-8")
    files[f"{name}/wiki.py"] = (TEMPLATE / "wiki.py").read_bytes()
    excluded = [f"/{prefix}{name}/", *([] if left_out else [f"/{prefix}{AGENTS}"])] if local and exclude else []

    report = {"created": [], "updated": [], "unchanged": []}
    for file, content in files.items():
        path = project / file
        before = path.read_bytes() if path.is_file() else None
        report["created" if before is None else "unchanged" if before == content else "updated"].append(file)
        if before != content:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(content)
    missing = [line for line in excluded if line not in lines]
    if missing:
        exclude.parent.mkdir(exist_ok=True)
        exclude.write_text("".join(f"{line}\n" for line in [*lines, *missing]), encoding="utf-8")
    return {**report, "excluded": excluded, "hidden_from_claude": hidden_from_claude(project, Path.home()), "block_left_out": left_out}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="setup.py", description="Put a wiki for coding agents into a project, or bring it up to date.")
    parser.add_argument("project", type=Path)
    parser.add_argument("--name", help="the wiki's folder, for the first run (default: wiki)")
    parser.add_argument("--local", action="store_true", help="keep the wiki out of git")
    args = parser.parse_args(argv)
    if not args.project.is_dir():
        parser.error(f"no folder {args.project}")
    if args.name is not None and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.name):
        parser.error("--name takes the name of one folder: letters, digits, dots, dashes and underscores")
    try:
        report = set_up(args.project.resolve(), args.name, args.local)
    except Refused as reason:
        print(reason, file=sys.stderr)
        return 1
    print(json.dumps(report, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
