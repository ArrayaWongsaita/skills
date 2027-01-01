"""What the skill's text shows is true: the example runs, the script prints the block that stands there, and has nothing to ask about the example."""

import json
import re
import subprocess
import textwrap

from conftest import SKILL, places
from test_on_a_page import with_packages

TEXT = (SKILL / "SKILL.md").read_text(encoding="utf-8")
EXAMPLE, SENTENCES = (textwrap.dedent(block) for block in re.findall(r"^ *```ts\n(.*?)^ *```", TEXT, re.DOTALL | re.MULTILINE))

AROUND = """
let today = new Date("2027-03-01");
const office = openOffice(() => today);
const course = (startsOn: string, price: number): Course => ({ title: "Thai", price, startsOn: new Date(startsOn) });
const outcome = (call: () => unknown) => { try { return call(); } catch (error) { return (error as Error).message; } };

const thai = course("2027-03-09", 1000);
const numbers = [office.book("Ben", thai), office.book("Ann", thai)];
const doorList = office.doorList(thai);
const eightDaysBefore = office.cancel(1);
today = new Date("2027-03-02");
const sevenDaysBefore = office.cancel(2);

const cheap = course("2027-03-03", 60);
const full = course("2027-03-03", 100);
const number = office.book("Cy", cheap);
for (let place = 1; place <= 12; place += 1) office.book(`Student ${place}`, full);

console.log(JSON.stringify([
  numbers, doorList, eightDaysBefore, sevenDaysBefore, office.doorList(thai),
  outcome(() => office.cancel(1)), outcome(() => office.cancel(99)),
  outcome(() => office.book("Dee", full)), office.cancel(number),
  (office.cancel(number + 1), office.book("Dee", full)),
  (today = new Date("2027-03-03"), outcome(() => office.cancel(number + 2))),
]));
"""


def test_the_example_does_what_its_request_says(tmp_path):
    (tmp_path / "example.ts").write_text(EXAMPLE + AROUND)
    done = subprocess.run(["node", "--disable-warning=ExperimentalWarning", "example.ts"], cwd=tmp_path, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout) == [
        [1, 2], "Ann\nBen", 950, 450, "",
        "already-cancelled", "booking-is-unknown",
        "course-is-full", 0,
        16,
        "course-has-started",
    ]


def test_the_script_prints_the_block_that_the_text_shows(project):
    (project / "src").mkdir()
    (project / "src/office.ts").write_text(EXAMPLE)
    (project / "sentences.ts").write_text(SENTENCES)
    done = subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.ts", "src/office.ts"], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)

    shown = textwrap.dedent(re.search(r"^ *```text\n(.*?)^ *```", TEXT, re.DOTALL | re.MULTILINE).group(1))
    assert shown.count("→") == 11
    assert done.stdout == f"```text\n{shown}```\n"


PLANT_LIST = """import { useState } from "react";

type Plant = { name: string; daysDry: number };

export function PlantList({ plants }: { plants: Plant[] }) {
  const [onlyThirsty, setOnlyThirsty] = useState(false);
  const shown = plants.filter((plant) => !onlyThirsty || plant.daysDry >= 7);

  return (
    <section>
      <label>
        <input type="checkbox" checked={onlyThirsty} onChange={(event) => setOnlyThirsty(event.target.checked)} />
        Only thirsty
      </label>
      <ul>
        {shown.map((plant) => (
          <li key={plant.name}>
            {plant.name}
            {plant.daysDry >= 7 && <b>thirsty</b>}
            <button>Water</button>
          </li>
        ))}
      </ul>
    </section>
  );
}
"""


def test_the_example_of_a_component(project):
    """The text shows the first of its two sentences."""
    with_packages(project, "jsdom")
    [sentences] = re.findall(r"^```tsx\n(.*?)^```", TEXT, re.DOTALL | re.MULTILINE)
    (project / "src").mkdir()
    (project / "src/plant-list.tsx").write_text(PLANT_LIST)
    (project / "sentences.tsx").write_text(sentences)
    done = subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.tsx", "src/plant-list.tsx"], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)

    shown = re.findall(r"^```text\n(.*?)^```", TEXT, re.DOTALL | re.MULTILINE)[0]
    assert f"\n\n{shown}\n" in done.stdout, done.stdout + done.stderr
    assert '→ - Fern thirsty [Water]\n' in done.stdout
    assert "To look at:" not in done.stdout


def test_the_sentences_stand_in_the_request():
    request = " ".join(line.removeprefix(">").removeprefix(" -").strip() for line in TEXT.splitlines() if line.startswith(">"))
    sentences = re.findall(r'^  \["(.+?)", ', SENTENCES, re.MULTILINE)
    assert len(sentences) == 9
    assert all(sentence in request for sentence in sentences)


def test_the_checker_has_nothing_to_say_about_the_example(project):
    assert places(project, EXAMPLE) == []


def test_every_file_that_the_text_names_is_there():
    named = re.findall(r"(?<!\w)((?:references|scripts)/[\w.-]+)", TEXT)
    assert set(named) == {"references/architecture.md", "scripts/readable.mjs", "scripts/side-by-side.mjs"}
    assert all((SKILL / name).is_file() for name in named)


def test_the_head_of_the_skill():
    assert re.search(r"^name: readable-code$", TEXT, re.MULTILINE)
    description = re.search(r"^description: (.+)$", TEXT, re.MULTILINE).group(1)
    assert description.startswith("Use when") and len(description) <= 500
