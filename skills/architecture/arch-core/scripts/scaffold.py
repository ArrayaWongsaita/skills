#!/usr/bin/env python3
"""Create or update the architecture project template in a project folder.

    scaffold.py <project_dir> [--skip-install] [--upgrade-major]

It creates what is missing and brings the project's copy of the template up to date: the contract is always replaced; a file the project has not
changed (it matches a version in template-versions.json) is replaced by the current version; a file the project
changed is never overwritten and is listed under `kept`. The contract goes to docs/architecture/contract.md.
When the contract's MAJOR version differs from the project's, nothing is touched: bring the code in line with the
new contract first, then run again with --upgrade-major. A project whose MAJOR is ahead of the skill's needs the skill
updated. The report is JSON on stdout.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "template"
VERSIONS_FILE = "template-versions.json"  # beside the template: every version of each template file that shipped
SKIP_DIRS = ("node_modules", "dist")
SKIP_NAMES = (".DS_Store",)
DESTINATIONS = {"contract.md": "docs/architecture/contract.md"}  # template path -> project path, when they differ
CONTRACT = "contract.md"
PACKAGE_FILES = ("package.json", "pnpm-lock.yaml", "pnpm-workspace.yaml")  # a new or updated one needs an install
VERSION_LINE = re.compile(r"^Contract version:\s*(\d+)\.\d+\.\d+", re.MULTILINE)
PNPM_MISSING = "pnpm is needed to install the checkers: install Node.js 20 or later from https://nodejs.org and pnpm from https://pnpm.io/installation"


class ScaffoldError(Exception):
    pass


def template_files(template_dir: Path) -> dict[str, str]:
    """The template's files, relative to its root: no node_modules or build output."""
    files = {}
    for root, dirs, names in os.walk(template_dir):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(names):
            if name not in SKIP_NAMES:
                path = Path(root) / name
                files[path.relative_to(template_dir).as_posix()] = path.read_text(encoding="utf-8")
    return files


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_versions(template_dir: Path) -> dict[str, list[str]]:
    path = template_dir.parent / VERSIONS_FILE
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def contract_major(text: str) -> int | None:
    found = VERSION_LINE.search(text)
    return int(found.group(1)) if found else None


def _check_major(project_contract: Path, template_text: str, upgrade_major: bool) -> None:
    if not project_contract.is_file():
        return
    project_major = contract_major(project_contract.read_text(encoding="utf-8"))
    skill_major = contract_major(template_text)
    if project_major is None or skill_major is None or project_major == skill_major:
        return
    if project_major > skill_major:
        raise ScaffoldError(f"the project's contract is MAJOR {project_major}, ahead of this skill's {skill_major}: update the skill (npx skills update) and run again")
    if not upgrade_major:
        raise ScaffoldError(
            f"the project's contract is MAJOR {project_major} but this skill ships MAJOR {skill_major}: read the new contract, "
            f"bring the code in line with it, then run again with --upgrade-major. Nothing was changed."
        )


def _run_install(root: Path) -> None:
    done = subprocess.run(["pnpm", "install"], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if done.returncode != 0:
        raise ScaffoldError(f"pnpm install failed:\n{done.stdout}")


def _sync(path: Path, rel: str, destination: str, text: str, versions: dict, report: dict) -> bool:
    """Create, update or keep one file; true when it is a package file that was created or updated."""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        report["created"].append(destination)
        return rel in PACKAGE_FILES
    try:
        current = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        current = None
    if current == text:
        report["unchanged"].append(destination)
        return False
    if rel == CONTRACT or (current is not None and text_hash(current) in versions.get(rel, [])):
        path.write_text(text, encoding="utf-8")
        report["updated"].append(destination)
        return rel in PACKAGE_FILES
    report["kept"].append(destination)
    return False


def scaffold(project: Path, template_dir: Path = TEMPLATE_DIR, skip_install: bool = False, upgrade_major: bool = False) -> dict:
    files = template_files(template_dir)
    versions = load_versions(template_dir)
    _check_major(project / DESTINATIONS[CONTRACT], files[CONTRACT], upgrade_major)
    report = {"created": [], "updated": [], "kept": [], "unchanged": [], "installed": False}
    needs_install = (project / "package.json").exists() and not (project / "node_modules").exists()
    for rel, text in files.items():
        destination = DESTINATIONS.get(rel, rel)
        path = project / destination
        try:
            needs_install |= _sync(path, rel, destination, text, versions, report)
        except OSError as error:
            raise ScaffoldError(f"cannot write {destination}: {error.strerror or error}. Nothing after it was written; fix the path and run again.") from error
    if needs_install and not skip_install:
        if shutil.which("pnpm") is None:
            raise ScaffoldError(PNPM_MISSING)
        _run_install(project)
        report["installed"] = True
    return report


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Create or update the architecture project template.")
    parser.add_argument("project_dir")
    parser.add_argument("--skip-install", action="store_true")
    parser.add_argument("--upgrade-major", action="store_true")
    args = parser.parse_args(argv[1:])
    project = Path(args.project_dir)
    project.mkdir(parents=True, exist_ok=True)
    try:
        report = scaffold(project, skip_install=args.skip_install, upgrade_major=args.upgrade_major)
    except ScaffoldError as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
