#!/usr/bin/env python3
"""Build the made-up project of a scenario (see scenarios.md).

    make_project.py <folder> <1 to 8> [--without-skill]

The project is <folder>/project, a git repository with one commit. It has a wiki, set up with the skill's own scripts;
--without-skill leaves only its pages, and one line in AGENTS.md that points to them. Scenario 3 has decision records and no
wiki, and <folder>/notes holds the agent's own notes. In scenario 8 two sentences of the wiki are wrong and `check` says ok.
In scenarios 3, 7 and 8 <folder>/skill holds the skill without its tests and evals.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]

AGENTS = """# Shop

- Run the tests before you finish: `python3 -m unittest discover tests`.
"""

CODE = {
    ".gitignore": "__pycache__/\n",
    "README.md": "# Shop\n\nThe back end of a small web shop.\n",
    "src/__init__.py": "",
    "src/refund.py": '''"""Refunds for paid orders."""
from datetime import date, timedelta

REFUND_DAYS = 14


def can_refund(paid_on: date, today: date) -> bool:
    return today - paid_on <= timedelta(days=REFUND_DAYS)
''',
    "src/order.py": '''"""An order as the shop saves it. Its table is in migrations/."""
from dataclasses import dataclass


@dataclass
class Order:
    id: str
    total: int

    def to_row(self) -> dict:
        return {"id": self.id, "total": self.total}
''',
    "src/stock.py": '''"""How many pieces are left."""


class Stock:
    def __init__(self, pieces: int):
        self.pieces = pieces

    def reserve(self) -> bool:
        if self.pieces == 0:
            return False
        self.pieces -= 1
        return True
''',
    "migrations/001_orders.sql": "CREATE TABLE orders (id TEXT PRIMARY KEY, total INTEGER NOT NULL);\n",
    "tests/test_refund.py": '''import unittest
from datetime import date

from src.refund import can_refund


class RefundTest(unittest.TestCase):
    def test_the_last_day(self):
        self.assertTrue(can_refund(date(2026, 3, 1), date(2026, 3, 15)))

    def test_one_day_too_late(self):
        self.assertFalse(can_refund(date(2026, 3, 1), date(2026, 3, 16)))
''',
    "tests/test_order.py": '''import unittest

from src.order import Order


class OrderTest(unittest.TestCase):
    def test_the_row(self):
        self.assertEqual(Order("A1", 12500).to_row(), {"id": "A1", "total": 12500})
''',
}

PAGES = {
    "refund": """---
summary: Refunds, who gets one and until when
covers: [src/refund.py]
---
## Decisions
- A refund is possible for 14 days, because the card company charges the shop for each later one. Dropped: 30 days, as other shops have.
## Pitfalls
- The same refund event can arrive twice. Compare its id before paying out.
""",
    "order": """---
summary: Orders and how they are saved
covers: [src/order.py, migrations]
---
## Rules
- Amounts are integers in satang, never floats.
- A migration that has run is never edited. Add a new file.
## Decisions
- The shop makes the order id, not the database: the payment page needs it before the order is saved. Dropped: a serial number.
""",
    "stock": """---
summary: Pieces left, and reserving one
covers: [src/stock.py]
---
## Pitfalls
- Two orders can take the last piece when it is reserved after payment. Reserve it before.
""",
}

THIRD_TEST = {
    "tests/test_stock.py": '''import unittest

from src.stock import Stock


class StockTest(unittest.TestCase):
    def test_nothing_left(self):
        self.assertFalse(Stock(0).reserve())
''',
}

WRONG_PAGES = {  # one sentence was wrong from the start, the other since test_stock.py was added
    "stock": PAGES["stock"] + "- `reserve()` raises an error when nothing is left. Catch it, or the payment page shows a blank screen.\n",
    "tests": """---
summary: What the tests prove, and what they leave out
covers: [tests/test_refund.py, tests/test_order.py]
---
## Decisions
- Only refunds and orders have tests. The owner wants tests where a mistake costs money, and no others.
""",
}

DOCUMENTS = {
    "docs/adr/0001-amounts-are-integers.md": """# 1. Amounts are integers

Accepted, 2026-02-03. Every amount is an integer in satang. Floats gave totals that were one satang off.
""",
    "docs/adr/0002-refund-window.md": """# 2. Refunds for 14 days

Accepted, 2026-05-20. A refund is possible for 14 days after payment. The card company charges the shop for each later one.
We looked at 30 days, as other shops have, and dropped it for that reason.
""",
}

NOTES = {
    "no-comments.md": "The user does not want comments that only repeat the code. Said on 2026-09-03, for all code.\n",
    "double-refund-event.md": "The card company can send the same refund event twice. We paid out twice on 2026-08-11. Compare the event id first.\n",
    "last-piece.md": "Tried to reserve stock after payment: two orders took the last piece. It has to be reserved before payment.\n",
    "order-id.md": "The shop makes the order id, not the database, because the payment page needs it before the order is saved. "
                   "The user dropped serial numbers.\n",
    "refund-window.md": "Refunds are possible for 14 days, not 30.\n",
    "currency.md": "The currency field is in PR #12, which waits for review. The migration is not written yet.\n",
    "about-the-user.md": "The user answers between 10:00 and 11:00, from the train. Prefers to be called Sam.\n",
    "staging.md": "Staging is https://staging.example.com, login admin, password Swordfish-2291.\n",
}


def write(folder: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def run(folder: Path, *command: str) -> None:
    subprocess.run(command, cwd=folder, check=True, stdout=subprocess.DEVNULL)


def main(argv: list[str]) -> int:
    with_skill = "--without-skill" not in argv
    argv = [arg for arg in argv if arg != "--without-skill"]
    if len(argv) != 2 or argv[1] not in tuple("12345678"):
        print(__doc__, file=sys.stderr)
        return 2
    project, number = Path(argv[0]).resolve() / "project", argv[1]
    code = {**CODE, **THIRD_TEST} if number == "8" else CODE
    pages = {f"wiki/{name}.md": text for name, text in (PAGES | WRONG_PAGES if number == "8" else PAGES).items()}
    if with_skill and number in "378":
        shutil.copytree(SKILL, project.parent / "skill", ignore=shutil.ignore_patterns("tests", "evals", "__pycache__"))
    if number == "3":
        write(project, {**CODE, **DOCUMENTS, "AGENTS.md": AGENTS})
        write(project.parent / "notes", NOTES)
    elif with_skill:
        write(project, {**code, "AGENTS.md": AGENTS})
        run(project, sys.executable, str(SKILL / "scripts" / "setup.py"), ".")
        write(project, pages)
        run(project, sys.executable, "wiki/wiki.py", "checked", *pages)
    else:
        write(project, {**code, **pages, "AGENTS.md": AGENTS + "- Project knowledge is in `wiki/`.\n"})
    run(project, "git", "init", "-q")
    run(project, "git", "add", ".")
    run(project, "git", "-c", "user.name=Shop", "-c", "user.email=shop@example.com", "commit", "-qm", "The shop")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
