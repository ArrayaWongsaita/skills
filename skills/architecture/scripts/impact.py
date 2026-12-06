#!/usr/bin/env python3
"""List the skills that rely on a contract section or on another skill.

    impact.py contract          every skill that records a contract version
    impact.py "<Section>"       skills that rely on that contract section
    impact.py <skill-name>      skills that link a heading or file of that skill

Run it before you change what others rely on, then review each skill it prints.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import contract_lib  # noqa: E402


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    text = contract_lib.CONTRACT_PATH.read_text(encoding="utf-8")
    try:
        found = contract_lib.dependents(contract_lib.SKILLS_ROOT, text, argv[1])
    except contract_lib.ContractError as error:
        print(error, file=sys.stderr)
        return 2
    for skill, relies_on in found:
        print(f"{skill} · {relies_on}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
