import json
import re
import subprocess
import sys

import pytest

from conftest import SKILL_DIR

REFERENCES = {"references/start.md", "references/writing.md"}


def text(name: str) -> str:
    return (SKILL_DIR / name).read_text(encoding="utf-8")


@pytest.fixture
def everything() -> str:
    return "\n".join(text(name) for name in ("SKILL.md", *sorted(REFERENCES), "template/agents-block.md"))


def test_the_frontmatter_names_the_folder_and_says_when_to_use_it():
    fields = dict(line.split(": ", 1) for line in re.match(r"---\n(.*?)\n---\n", text("SKILL.md"), re.S).group(1).split("\n"))
    assert fields["name"] == SKILL_DIR.name == "vitest-unit"
    assert fields["description"].startswith("Use when") and len(fields["description"]) <= 1024


def test_the_skill_is_short():
    assert len(text("SKILL.md").split()) < 1200


def test_the_references_are_linked_and_there_are_no_others():
    assert set(re.findall(r"references/[\w-]+\.md", text("SKILL.md"))) == REFERENCES
    assert {f"references/{path.name}" for path in (SKILL_DIR / "references").iterdir()} == REFERENCES


def test_every_script_and_flag_in_the_texts_exists(everything):
    assert set(re.findall(r"<skill>/(scripts/[\w.]+)", everything)) == {"scripts/setup.py"}
    assert '"--since"' in text("template/unit-changed.mjs") and '"--scripts"' in text("scripts/setup.py")
    for flag in ("--since", "--max", "--seconds"):
        assert flag in text("SKILL.md") and f'"{flag}"' in text("template/unit-faults.mjs")


def test_the_limits_in_the_text_are_those_of_the_script():
    script = text("template/unit-faults.mjs")
    assert "`--max` (60 faults) and `--seconds` (30 for" in text("SKILL.md")
    assert "given.max ?? 60" in script and "given.seconds ?? 30" in script


def test_the_examples_run_and_notice_every_fault(project):
    table, plain = re.findall(r"^```ts\n(.*?)^```$", text("references/writing.md"), re.S | re.M)
    project.write("src/discount.test.ts", table)
    project.write("src/order.test.ts", plain)
    project.write("src/discount.ts", """export function priceWith(code: string, total: number, { today = "2026-06-01" } = {}): number {
  if (today > "2026-12-31") throw new Error("This code has expired");
  if (total >= 100) return total - total / 10;
  return total;
}
""")
    project.write("src/order.ts", """export function cancel(order: { status: string }) {
  if (order.status === "shipped") return { ok: false, reason: "already shipped" };
  return { ok: true };
}
""")
    assert "5 passed" in project.run("unit-changed").stdout
    told = project.run("unit-faults").stdout
    assert "No test notices these 2 of" in told, told
    assert "discount.ts:2 with >= in" in told and "order.ts:2 always takes" in told  # the day itself, and an order that can be cancelled


def test_every_field_of_the_report_is_explained(project):
    report = json.loads(subprocess.run([sys.executable, str(SKILL_DIR / "scripts/setup.py"), str(project.root)], capture_output=True, text=True).stdout)
    rows = re.findall(r"^\| (`.*?`) \|", text("references/start.md"), re.M)
    assert set(re.findall(r"`(\w+)`", " ".join(rows))) == set(report)
