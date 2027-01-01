"""In the description of a pull request the same block is a list with boxes: GitHub keeps what the reviewer has ticked off."""

import subprocess

from conftest import SKILL
from test_side_by_side import OFFICE, ROWS, TOP


def described(project, rows, *files):
    (project / "office.ts").write_text(OFFICE)
    (project / "sentences.ts").write_text(rows)
    done = subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "--pull-request", "sentences.ts", *(files or ["office.ts"])], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert done.returncode == 0, done.stderr
    return done


def test_a_list_to_tick_off(project):
    done = described(project, ROWS)
    assert done.stdout == """
Each sentence of the request, its lines in `office.ts`, and what came out when they were called:

<details><summary>The calls use these values.</summary>

```ts
let day = 1
const start = new Date(Date.UTC(2027, 2, 20))
const { book, cancel, doorList } = openOffice(() => new Date(Date.UTC(2027, 2, day)))
```

</details>

- [ ] `book` gives the number.
  ```text
  :7  return bookings.length;
      book("Ben", 1000, start) → 1 · book("Ann", 1000, start) → 2
  ```
- [ ] A booking without a name is refused.
  ```text
  :5  if (student === "") refuse("no-name");
      book("", 1000, start) → throws no-name
  ```
- [ ] The door list has a line for each student.
  ```text
  :22  .map((booking) => booking.student)
      doorList() → Ben ↵ Ann
  ```
- [ ] More than 7 days before the start all the money goes back, later half of it.
  ```text
  :15  const daysToStart = (booking.start.getTime() - now().getTime()) / 86_400_000;
  :16  return daysToStart > 7 ? booking.price : booking.price / 2;
      day = 12; cancel(1) → 1000 · day = 13; cancel(2) → 500
  ```
- [ ] What is cancelled or unknown is refused.
  ```text
  :12  if (booking.isCancelled) refuse("already-cancelled");
  :11  const booking = bookings[number - 1] ?? refuse("no-such-booking");
      cancel(1) → throws already-cancelled · cancel(9) → throws no-such-booking
  ```

No sentence names what these lines decide: :21
"""
    assert done.stderr == ""


def test_each_sentence_has_a_box_of_its_own(project):
    """Two sentences about one line, and one whose line says it all."""
    done = described(project, TOP + """export default [
      ["A booking without a name is refused.", 'student === ""'],
      ["More than 7 days before the start all the money goes back,", "return daysToStart > 7"],
      ["later half of it.", "return daysToStart > 7", () => { book("Ben", 1000, start); day = 13; return cancel(1); }],
    ];""")
    assert """
- [ ] A booking without a name is refused.
  ```text
  :5  if (student === "") refuse("no-name");
  ```
- [ ] More than 7 days before the start all the money goes back,
- [ ] later half of it.
  ```text
  :16  return daysToStart > 7 ? booking.price : booking.price / 2;
      book("Ben", 1000, start); day = 13; cancel(1) → 500
  ```
""" in done.stdout, done.stdout


def test_a_long_sentence_stays_in_one_line(project):
    """GitHub breaks it where it has to, and a list ends where a line begins anew."""
    sentence = "The door list has a line for each student whose booking is not cancelled, in the order in which the bookings were made at the desk of the office."
    assert f"\n- [ ] {sentence}\n  ```text\n" in described(project, TOP + f'export default [["{sentence}", ".join"]];').stdout


def test_what_is_open_does_not_get_into_the_description(project):
    done = described(project, ROWS.replace("() => doorList()", "() => doorList().length()"))
    assert "To look at:\n- \"The door list has a line for each …\"" in done.stderr
    assert "To look at" not in done.stdout


def test_lines_of_several_files(project):
    (project / "prices.ts").write_text("export const half = (price: number) => price / 2;\n")
    done = described(project, TOP + 'import { half } from "./prices.ts";\nexport default [["Half of it.", "price / 2;", () => half(3)]];', "office.ts", "prices.ts")
    assert "its lines in `office.ts` and `prices.ts`, and" in done.stdout
    assert "- [ ] Half of it.\n  ```text\n  prices.ts:1  export const half = (price: number) => price / 2;\n      half(3) → 1.5\n  ```\n" in done.stdout


def test_a_path_of_this_computer_does_not_get_into_the_description(project):
    (project / "src").mkdir()
    (project / "src/prices.ts").write_text("export const half = (price: number) => price / 2;\n")
    done = described(project, 'import { half } from "./src/prices.ts";\nexport default [["Half of it.", "price / 2;", () => half(3)]];', str(project / "src/prices.ts"))
    assert "its lines in `src/prices.ts`, and" in done.stdout and str(project) not in done.stdout
