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

VERSION_LINE = re.compile(r"^Contract version: (\d+\.\d+\.\d+)$")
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
    inside = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            inside = not inside
        elif not inside:
            yield line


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
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise ContractError(f"{path.name} is not a valid versions file: {error}") from error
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
