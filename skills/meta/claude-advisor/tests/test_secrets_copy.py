from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]


def test_copy_is_the_same():
    source = SKILL.parent / "report-skill-issue" / "scripts" / "secrets_scan.py"
    assert (SKILL / "scripts" / "secrets_scan.py").read_bytes() == source.read_bytes()
