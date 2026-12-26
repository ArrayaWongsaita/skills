#!/usr/bin/env python3
"""Create or update the architecture project template in a project folder, or connect a stack to the project.

    scaffold.py <project_dir> [--skip-install] [--upgrade-major]
    scaffold.py <project_dir> --from <skill> [--skip-install]

It creates what is missing and brings the project's copy of the template up to date: the contract is always replaced; a file
the project has not changed (it matches a version in template-versions.json) is replaced by the current version; a file the
project changed is never overwritten and is listed under `kept`. Nothing is deleted: `retired` lists the files that only an
older template had. For a kept package.json, `package_json_lacks` lists what it does not have and `package_json_differs` the
scripts that the project wrote differently. The contract goes to docs/architecture/contract.md; another document there stops
the script.
When the contract's MAJOR version differs from the project's, nothing is touched without --upgrade-major. A project whose
MAJOR is ahead of the skill's needs the skill updated.
--from does the same with the template of a stack skill, which holds only the stack's own files. The project's contract has to be
of the MAJOR version that the skill was written for, and not older. The report is JSON on stdout.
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
REVIEWED = "reviewed-against.json"  # in a skill: the contract version it was written for
PACKAGE_FILES = ("package.json", "pnpm-lock.yaml", "pnpm-workspace.yaml")  # a new or updated one needs an install
VERSION_LINE = re.compile(r"^Contract version:\s*(\d+\.\d+\.\d+)", re.MULTILINE)
PNPM_MISSING = "pnpm is needed to install the checkers: install Node.js 22.18 or later from https://nodejs.org and pnpm from https://pnpm.io/installation"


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


def contract_version(text: str) -> str | None:
    found = VERSION_LINE.search(text)
    return found.group(1) if found else None


def _numbers(version: str) -> tuple[int, ...]:
    return tuple(int(number) for number in version.split("."))


def _project_version(project_contract: Path) -> str | None:
    """None when the project has no contract yet. Another document in its place is the project's own, so it stops the script."""
    if not project_contract.is_file():
        return None
    version = contract_version(project_contract.read_text(encoding="utf-8", errors="replace"))
    if version is None:
        raise ScaffoldError(f"{DESTINATIONS[CONTRACT]} is another document, without a line `Contract version: …`: move it or rename it, then run again. Nothing was changed.")
    return version


def _check_major(project_contract: Path, template_text: str, upgrade_major: bool) -> None:
    project_version = _project_version(project_contract)
    skill_version = contract_version(template_text)
    if project_version is None or skill_version is None:
        return
    project_major, skill_major = _numbers(project_version)[0], _numbers(skill_version)[0]
    if project_major == skill_major:
        return
    if project_major > skill_major:
        raise ScaffoldError(f"the project's contract is MAJOR {project_major}, ahead of this skill's {skill_major}: update the skill (npx skills update) and run again")
    if not upgrade_major:
        raise ScaffoldError(
            f"the project's contract is MAJOR {project_major} but this skill ships MAJOR {skill_major}: on a branch of its own, "
            f"run again with --upgrade-major, then change the code until `pnpm check` passes. Nothing was changed."
        )


def find_skill(name: str) -> Path:
    """A name is looked up beside arch-core, where every install puts the skills; anything with a slash is a path."""
    folder = Path(name) if "/" in name else TEMPLATE_DIR.parent.parent / name
    if not (folder / "template").is_dir() or not (folder / REVIEWED).is_file():
        raise ScaffoldError(f"no skill with template/ and {REVIEWED} at {folder}: install the skill, or give the path of its folder")
    return folder


def _check_reviewed_version(project_contract: Path, skill: Path) -> None:
    """A skill may need what a MINOR version added, so an older project is stopped too."""
    if not project_contract.is_file():
        raise ScaffoldError(f"the project has no {DESTINATIONS[CONTRACT]}: run scaffold.py on it without --from first")
    project_version = _project_version(project_contract)
    reviewed = json.loads((skill / REVIEWED).read_text(encoding="utf-8"))["contract"]
    has, needs = _numbers(project_version)[:2], _numbers(reviewed)[:2]
    if has[0] == needs[0] and has >= needs:
        return
    advice = f"update the skill {skill.name}" if has > needs else "run scaffold.py on the project without --from first"
    raise ScaffoldError(f"the project's contract is {project_version} but {skill.name} was written for {reviewed}: {advice}. Nothing was changed.")


def package_differences(project_text: str, template_text: str) -> dict[str, list[str]]:
    """What the project's package.json does not have, and the scripts it wrote differently. A project may pick its own versions."""
    project, template = json.loads(project_text), json.loads(template_text)
    installed = {**project.get("dependencies", {}), **project.get("devDependencies", {})}
    own_scripts = project.get("scripts", {})
    scripts = template.get("scripts", {})
    return {
        "package_json_lacks": (["type"] if "type" in template and "type" not in project else [])
        + [f"scripts.{name}" for name in scripts if name not in own_scripts]
        + [f"devDependencies.{name}" for name in template.get("devDependencies", {}) if name not in installed],
        "package_json_differs": [f"scripts.{name}" for name, command in scripts.items() if own_scripts.get(name, command) != command],
    }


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
    _check_major(project / DESTINATIONS[CONTRACT], files[CONTRACT], upgrade_major)
    report = _bring_up_to_date(project, files, load_versions(template_dir), skip_install)
    if "package.json" in report["kept"]:
        own_package = (project / "package.json").read_text(encoding="utf-8")
        try:
            report |= package_differences(own_package, files["package.json"])
        except json.JSONDecodeError as error:
            raise ScaffoldError(f"package.json is not valid JSON: {error}. Fix it and run again.") from error
    return report


def scaffold_stack(project: Path, skill: Path, skip_install: bool = False) -> dict:
    _check_reviewed_version(project / DESTINATIONS[CONTRACT], skill)
    return _bring_up_to_date(project, template_files(skill / "template"), load_versions(skill / "template"), skip_install)


def _bring_up_to_date(project: Path, files: dict[str, str], versions: dict[str, list[str]], skip_install: bool) -> dict:
    report = {"created": [], "updated": [], "kept": [], "unchanged": [], "retired": [], "package_json_lacks": [], "package_json_differs": [], "installed": False}
    needs_install = (project / "package.json").exists() and not (project / "node_modules").exists()
    for rel, text in files.items():
        destination = DESTINATIONS.get(rel, rel)
        try:
            needs_install |= _sync(project / destination, rel, destination, text, versions, report)
        except OSError as error:
            raise ScaffoldError(f"cannot write {destination}: {error.strerror or error}. Nothing after it was written; fix the path and run again.") from error
    report["retired"] = [rel for rel in versions if rel not in files and (project / rel).exists()]
    if needs_install and not skip_install:
        if shutil.which("pnpm") is None:
            raise ScaffoldError(PNPM_MISSING)
        _run_install(project)
        report["installed"] = True
    return report


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Create or update the architecture project template.")
    parser.add_argument("project_dir")
    parser.add_argument("--from", dest="skill", help="connect a stack: the name of its skill, or the path of the skill's folder")
    parser.add_argument("--skip-install", action="store_true")
    parser.add_argument("--upgrade-major", action="store_true")
    args = parser.parse_args(argv[1:])
    if args.skill and args.upgrade_major:
        parser.error("--upgrade-major updates the contract: run it without --from")
    project = Path(args.project_dir)
    project.mkdir(parents=True, exist_ok=True)
    try:
        if args.skill:
            report = scaffold_stack(project, find_skill(args.skill), skip_install=args.skip_install)
        else:
            report = scaffold(project, skip_install=args.skip_install, upgrade_major=args.upgrade_major)
    except ScaffoldError as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
