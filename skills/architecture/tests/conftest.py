import sys
from pathlib import Path

import pytest

ARCH_DIR = Path(__file__).resolve().parents[1]
SCRIPTS = ARCH_DIR / "scripts"
READABLE_SCRIPTS = ARCH_DIR / "readable-code" / "scripts"
CORE_SCRIPTS = ARCH_DIR / "arch-core" / "scripts"
for folder in (SCRIPTS, READABLE_SCRIPTS, CORE_SCRIPTS):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

CONTRACT_TEXT = "# Contract\n\nContract version: 1.0.0\n\n## Layout\nfolders\n\n## Rules\nrules\n"


@pytest.fixture
def scripts_dir() -> Path:
    return SCRIPTS


@pytest.fixture
def tmp_contract(tmp_path) -> Path:
    """A made-up contract with version 1.0.0 and the sections Layout and Rules."""
    path = tmp_path / "contract.md"
    path.write_text(CONTRACT_TEXT, encoding="utf-8")
    return path


@pytest.fixture
def skills_tree(tmp_path):
    """A made-up skills folder with helpers to add skills and their reviewed-against.json records."""
    import json

    root = tmp_path / "skills"
    root.mkdir()

    class Tree:
        path = root

        @staticmethod
        def skill(category: str, name: str, skill_md: str = "# skill\n", **files: str) -> Path:
            folder = root / category / name
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "SKILL.md").write_text(skill_md, encoding="utf-8")
            for rel, text in files.items():
                target = folder / rel.replace("__", "/")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8")
            return folder

        @staticmethod
        def record(category: str, name: str, data) -> Path:
            folder = root / category / name
            folder.mkdir(parents=True, exist_ok=True)
            target = folder / "reviewed-against.json"
            target.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
            return target

    return Tree
