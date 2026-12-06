import sys
from pathlib import Path

import pytest

ARCH_DIR = Path(__file__).resolve().parents[1]
SCRIPTS = ARCH_DIR / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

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
