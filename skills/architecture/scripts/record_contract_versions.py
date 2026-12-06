#!/usr/bin/env python3
"""Record the contract's current version and text hash in contract-versions.json.

    record_contract_versions.py [--note TEXT]

Run it after you bump the `Contract version:` line of the contract, and commit the JSON with the change.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import contract_lib  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Record the current contract version.")
    parser.add_argument("--note", default="", help="why this version exists")
    args = parser.parse_args()
    try:
        version = contract_lib.record(contract_lib.CONTRACT_PATH, contract_lib.VERSIONS_PATH, args.note)
    except contract_lib.ContractError as error:
        print(error, file=sys.stderr)
        return 1
    print(version or "already recorded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
