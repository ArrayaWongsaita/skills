"""Everything about the architecture contract and the records of what skills rely on.

The contract file carries a `Contract version:` line and `##` sections. Each version is recorded with a hash of its
text, so an edit that keeps the version fails a test until the version is bumped and recorded.
"""

import hashlib
import json
import re
from pathlib import Path

ARCH_DIR = Path(__file__).resolve().parents[1]
SKILLS_ROOT = ARCH_DIR.parent
CONTRACT_PATH = ARCH_DIR / "arch-core" / "template" / "contract.md"
VERSIONS_PATH = ARCH_DIR / "contract-versions.json"

VERSION_LINE = re.compile(r"^Contract version: ((?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*))$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
RECORD_COMMAND = "python3 skills/architecture/scripts/record_contract_versions.py"


class ContractError(Exception):
    pass


def text_hash(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def contract_version(text: str) -> str:
    found = [m.group(1) for line in text.splitlines() if (m := VERSION_LINE.match(line.strip()))]
    if len(found) != 1:
        raise ContractError(f"the contract needs exactly one 'Contract version: X.Y.Z' line, found {len(found)}")
    return found[0]


def _lines_outside_fences(text: str):
    """Lines outside fenced code blocks. A fence closes on a line of the same character, at least as long."""
    opener = None
    for line in text.splitlines():
        fence = FENCE.match(line)
        if opener is None:
            if fence:
                opener = fence.group(1)
            else:
                yield line
        elif fence and fence.group(1)[0] == opener[0] and len(fence.group(1)) >= len(opener) and line.strip() == fence.group(1):
            opener = None


def contract_sections(text: str) -> list[str]:
    names = [line[3:].strip() for line in _lines_outside_fences(text) if line.startswith("## ")]
    repeated = sorted({name for name in names if names.count(name) > 1})
    if repeated:
        raise ContractError(f"duplicate contract section: {', '.join(repeated)}")
    return names


def load_versions(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        versions = json.loads(path.read_text(encoding="utf-8"))["versions"]
    except (json.JSONDecodeError, UnicodeDecodeError, KeyError, TypeError) as error:
        raise ContractError(f"{path.name} is not a valid versions file: {error}") from error
    well_formed = isinstance(versions, list) and all(
        isinstance(entry, dict) and isinstance(entry.get("version"), str) and isinstance(entry.get("hash"), str)
        for entry in versions
    )
    if not well_formed:
        raise ContractError(f"{path.name} is not a valid versions file: 'versions' must be a list of entries with a version and a hash")
    return versions


def _as_tuple(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def record(contract_path: Path, versions_path: Path, note: str = "") -> str | None:
    text = contract_path.read_text(encoding="utf-8")
    version, digest = contract_version(text), text_hash(text)
    versions = load_versions(versions_path)
    for entry in versions:
        if entry["version"] == version:
            if entry["hash"] == digest:
                return None
            raise ContractError(f"version {version} is already recorded with different text: bump the version line first")
    if versions and _as_tuple(version) < _as_tuple(versions[-1]["version"]):
        raise ContractError(f"version {version} is lower than the latest recorded version {versions[-1]['version']}")
    versions.append({"version": version, "hash": digest, "note": note})
    versions_path.write_text(json.dumps({"versions": versions}, indent=1) + "\n", encoding="utf-8")
    return version


def check_versions(contract_path: Path, versions_path: Path) -> list[str]:
    text = contract_path.read_text(encoding="utf-8")
    try:
        version = contract_version(text)
        versions = load_versions(versions_path)
    except ContractError as error:
        return [str(error)]
    for entry in versions:
        if entry["version"] == version:
            if entry["hash"] == text_hash(text):
                return []
            return [f"contract text changed but version {version} did not: bump the version line, then run {RECORD_COMMAND}"]
    return [f"contract version {version} is not recorded: run {RECORD_COMMAND}"]


RECORD_FILE = "reviewed-against.json"
RECORD_KEYS = {"contract", "sections", "skills"}
LINK_KEYS = {"skill", "heading", "file"}
HEADING = re.compile(r"^#{1,6} (.+)$")


def find_skill_dirs(skills_root: Path, name: str) -> list[Path]:
    return sorted(path for path in skills_root.glob(f"*/{name}") if path.is_dir())


def find_records(skills_root: Path) -> list[Path]:
    return sorted(skills_root.glob(f"*/*/{RECORD_FILE}"))


def load_record(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ContractError(f"{path} is not valid JSON: {error}") from error
    if not isinstance(data, dict):
        raise ContractError(f"{path} must hold a JSON object")
    unknown = sorted(set(data) - RECORD_KEYS)
    if unknown:
        raise ContractError(f"{path} has unknown key(s): {', '.join(unknown)}")
    contract = data.get("contract")
    sections = data.get("sections", [])
    skills = data.get("skills", [])
    if contract is not None and not isinstance(contract, str):
        raise ContractError(f"{path}: 'contract' must be a string")
    if not isinstance(sections, list) or not all(isinstance(item, str) for item in sections):
        raise ContractError(f"{path}: 'sections' must be a list of strings")
    if not isinstance(skills, list):
        raise ContractError(f"{path}: 'skills' must be a list")
    for link in skills:
        if not isinstance(link, dict) or not isinstance(link.get("skill"), str):
            raise ContractError(f"{path}: every 'skills' entry needs a 'skill' name")
        unknown = sorted(set(link) - LINK_KEYS)
        if unknown or not ({"heading", "file"} & set(link)):
            raise ContractError(f"{path}: a 'skills' entry needs 'heading' or 'file' and only {sorted(LINK_KEYS)}: {link}")
        if not all(isinstance(value, str) for value in link.values()):
            raise ContractError(f"{path}: 'skills' entry values must be strings: {link}")
    return {"contract": contract, "sections": sections, "skills": skills}


def _has_heading(text: str, heading: str) -> bool:
    return any((m := HEADING.match(line)) and m.group(1).strip() == heading for line in _lines_outside_fences(text))


def _check_link(skills_root: Path, link: dict) -> str | None:
    name = link["skill"]
    folders = find_skill_dirs(skills_root, name)
    if not folders:
        return f"it links skill '{name}', which does not exist: fix or remove the link"
    if len(folders) > 1:
        names = ", ".join(str(folder.relative_to(skills_root)) for folder in folders)
        return f"it links skill '{name}', which is ambiguous ({names}): rename one"
    target = folders[0] / link.get("file", "SKILL.md")
    if not target.is_file():
        return f"it links {name}/{link.get('file', 'SKILL.md')}, which does not exist: fix the link or restore the file"
    heading = link.get("heading")
    if heading and not _has_heading(target.read_text(encoding="utf-8"), heading):
        return f"it links the heading '{heading}' in {name}/{target.name}, which is gone: review the skill, then update the link"
    return None


def check_record(path: Path, skills_root: Path, contract_text: str) -> list[str]:
    try:
        record_data = load_record(path)
    except ContractError as error:
        return [str(error)]
    found: list[str] = []
    try:
        current = contract_version(contract_text)
        known = contract_sections(contract_text)
    except ContractError as error:
        return [str(error)]
    if record_data["contract"] is not None and record_data["contract"] != current:
        found.append(
            f"it relies on contract {record_data['contract']} but the contract is {current}: "
            f"review the skill, then update its reviewed-against.json"
        )
    found += [f"it relies on contract section '{name}', which does not exist" for name in record_data["sections"] if name not in known]
    found += [message for link in record_data["skills"] if (message := _check_link(skills_root, link))]
    return found


def check_all(skills_root: Path, contract_path: Path) -> list[str]:
    text = contract_path.read_text(encoding="utf-8")
    found = []
    for path in find_records(skills_root):
        label = path.relative_to(skills_root)
        found += [f"{label}: {message}" for message in check_record(path, skills_root, text)]
    return found


def dependents(skills_root: Path, contract_text: str, target: str) -> list[tuple[str, str]]:
    """Skills that rely on `target`: the word `contract`, a contract section, or a skill name."""
    is_contract = target == "contract"
    is_section = target in contract_sections(contract_text)
    is_skill = bool(find_skill_dirs(skills_root, target))
    if not (is_contract or is_section or is_skill):
        raise ContractError(f"'{target}' is not 'contract', a contract section or a skill")
    found = []
    for path in find_records(skills_root):
        skill = str(path.parent.relative_to(skills_root))
        data = load_record(path)
        if is_contract and data["contract"] is not None:
            found.append((skill, f"contract {data['contract']}"))
        if is_section and target in data["sections"]:
            found.append((skill, f"contract section '{target}'"))
        if is_skill:
            for link in data["skills"]:
                if link["skill"] == target:
                    what = " ".join(f"{key} '{link[key]}'" for key in ("file", "heading") if key in link)
                    found.append((skill, f"{target}: {what}"))
    return sorted(found)
