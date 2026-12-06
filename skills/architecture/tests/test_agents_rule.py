import re

from conftest import ARCH_DIR

REPO = ARCH_DIR.parents[1]
AGENTS = (REPO / "AGENTS.md").read_text(encoding="utf-8")


def test_agents_md_names_the_contract_workflow():
    for needed in (
        "skills/architecture/scripts/record_contract_versions.py",
        "skills/architecture/scripts/impact.py",
        "reviewed-against.json",
        "pytest skills/architecture/tests -q",
    ):
        assert needed in AGENTS, needed


def test_every_architecture_file_agents_md_names_exists():
    named = set(re.findall(r"skills/architecture/[\w./-]+\.(?:py|md|json)", AGENTS))
    assert named
    assert [path for path in sorted(named) if not (REPO / path).is_file()] == []
