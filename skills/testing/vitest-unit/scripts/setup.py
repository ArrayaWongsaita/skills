#!/usr/bin/env python3
"""Put the scripts that run the unit tests of what changed, and plant faults in it, into a project, or bring them up to date.

    setup.py <project> [--scripts scripts]

It writes `unit-files.mjs`, `unit-changed.mjs` and `unit-faults.mjs` into the folder of the scripts, always as the skill's
copies, the scripts `unit:changed` and `unit:faults` in package.json, and a block in AGENTS.md. Everything else in these files
stays as it is. A project with the contract of the arch-* skills has its own rules and `pnpm faults`: there it stops.

The report is JSON on stdout: the files `created`, `updated` and `unchanged`; `kept`, the scripts in package.json that have
one of the two names and other content, and were left alone; `hidden_from_claude`, the file `by` which Claude Code does not
read AGENTS.md, with the line to `add` and the file `to` which it goes.
Exit codes: 0 done, 1 refused before anything was written, or stopped by the system (stderr says why), 2 wrong use.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "template"
BEGIN, END = "<!-- BEGIN:vitest-unit", "<!-- END:vitest-unit -->"
AGENTS = "AGENTS.md"
CONTRACT = "docs/architecture/contract.md"
SCRIPTS = ("unit-changed.mjs", "unit-faults.mjs", "unit-files.mjs")
CLAUDE_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md")
RUN = {"pnpm-lock.yaml": "pnpm", "yarn.lock": "yarn", "bun.lock": "bun run", "bun.lockb": "bun run", "package-lock.json": "npm run"}


class Refused(Exception):
    pass


def read(path: Path) -> str:
    try:
        return path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        raise Refused(f"{path.name} is not UTF-8 text") from None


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
        raise Refused(f"the vitest-unit block in {AGENTS} is broken: it needs one BEGIN line and one END line after it")
    return text[:start] + block + text[end + len(END):]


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


def with_scripts(text: str, wanted: dict[str, str]) -> tuple[str, list[str]]:
    """package.json with the scripts it lacks, and the names that it has with other content."""
    try:
        package = json.loads(text)
    except ValueError as reason:
        raise Refused(f"package.json is not JSON: {reason}") from None
    if not isinstance(package, dict) or not isinstance(package.get("scripts", {}), dict):
        raise Refused("package.json needs an object, and its scripts too")
    there = package.get("scripts", {})
    kept = [name for name, command in wanted.items() if there.get(name, command) != command]
    missing = {name: command for name, command in wanted.items() if name not in there}
    if not missing:
        return text, kept
    after = {**package, "scripts": {**there, **missing}}
    # Behind the opening bracket, so that the rest keeps its form. Another object may have "scripts" too: take what fits.
    for found in re.finditer(r'"scripts"\s*:\s*\{(\s*)(?=")', text):
        lines = "".join(f"{json.dumps(name)}: {json.dumps(command)},{found[1] or ' '}" for name, command in missing.items())
        changed = text[:found.end()] + lines + text[found.end():]
        if json.loads(changed) == after:
            return changed, kept
    indent = re.search(r"\n([ \t]+)", text)
    return json.dumps(after, indent=indent[1] if indent else 2, ensure_ascii=False) + "\n", kept


def package_manager(project: Path) -> str:
    """How the project runs a script: from the nearest lock file, up to the top of its repository."""
    for folder in (project, *project.parents):
        for lock, command in RUN.items():
            if (folder / lock).is_file():
                return command
        if (folder / ".git").exists():
            break
    return "pnpm"


def set_up(project: Path, scripts: str) -> dict:
    package = project / "package.json"
    if not package.is_file():
        raise Refused("there is no package.json in this folder")
    if (project / CONTRACT).is_file() and "Contract version:" in read(project / CONTRACT):
        raise Refused(f"this project follows {CONTRACT}, which has its own rules for tests and `pnpm faults`")
    for file in (AGENTS, scripts):
        if not (project / file).resolve().is_relative_to(project):
            raise Refused(f"{file} is a link to a place outside the project")

    run = package_manager(project)
    block = (TEMPLATE / "agents-block.md").read_text(encoding="utf-8").strip()
    flags = " --" if run == "npm run" else ""
    for mark, value in {"changed": f"{run} unit:changed", "faults": f"{run} unit:faults", "flags": flags}.items():
        block = block.replace("{" + mark + "}", value)
    wanted = {f"unit:{name}": f"node {scripts}/unit-{name}.mjs" for name in ("changed", "faults")}
    package_text, kept = with_scripts(read(package), wanted)
    files = {f"{scripts}/{name}": (TEMPLATE / name).read_bytes() for name in SCRIPTS}
    files["package.json"] = package_text.encode("utf-8")
    files[AGENTS] = put_block(read(project / AGENTS) if (project / AGENTS).is_file() else "", block).encode("utf-8")

    report = {"created": [], "updated": [], "unchanged": []}
    for file, content in sorted(files.items()):
        path = project / file
        before = path.read_bytes() if path.is_file() else None
        report["created" if before is None else "unchanged" if before == content else "updated"].append(file)
        if before != content:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    return {**report, "kept": kept, "hidden_from_claude": hidden_from_claude(project, Path.home())}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="setup.py", description="Put the scripts for the unit tests of what changed into a project.")
    parser.add_argument("project", type=Path)
    parser.add_argument("--scripts", default="scripts", help="the folder for the three scripts (default: scripts)")
    args = parser.parse_args(argv)
    if not args.project.is_dir():
        parser.error(f"no folder {args.project}")
    if not re.fullmatch(r"[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)*", args.scripts) or ".." in args.scripts:
        parser.error("--scripts takes a folder inside the project, such as scripts or tools/unit")
    try:
        report = set_up(args.project.resolve(), args.scripts)
    except (Refused, OSError) as reason:
        print(reason, file=sys.stderr)
        return 1
    print(json.dumps(report, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
