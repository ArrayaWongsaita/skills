"""The request and the code stand side by side, with what real calls gave, and the script asks about what is open."""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from conftest import SKILL, git

OFFICE = """export function openOffice(now: () => Date) {
  const bookings: { student: string; price: number; start: Date; isCancelled: boolean }[] = [];

  function book(student: string, price: number, start: Date): number {
    if (student === "") refuse("no-name");
    bookings.push({ student, price, start, isCancelled: false });
    return bookings.length;
  }

  async function cancel(number: number): Promise<number> {
    const booking = bookings[number - 1] ?? refuse("no-such-booking");
    if (booking.isCancelled) refuse("already-cancelled");

    booking.isCancelled = true;
    const daysToStart = (booking.start.getTime() - now().getTime()) / 86_400_000;
    return daysToStart > 7 ? booking.price : booking.price / 2;
  }

  function doorList(): string {
    return bookings
      .filter((booking) => !booking.isCancelled || booking.price === 0)
      .map((booking) => booking.student)
      .join("\\n");
  }

  return { book, cancel, doorList };
}

function refuse(reason: string): never {
  throw new Error(reason);
}
"""

TOP = """
import { openOffice } from "./office.ts";
let day = 1;
const start = new Date(Date.UTC(2027, 2, 20));
const { book, cancel, doorList } = openOffice(() => new Date(Date.UTC(2027, 2, day)));
"""

ROWS = TOP + """
export default [
  ["`book` gives the number.", "return bookings.length", () => book("Ben", 1000, start), () => book("Ann", 1000, start)],
  ["A booking without a name is refused.", 'student === ""', () => book("", 1000, start)],
  ["The door list has a line for each student.", ".map((booking) => booking.student)", () => doorList()],
  ["More than 7 days before the start all the money goes back, later half of it.", ["const daysToStart", "return daysToStart > 7"],
    async () => { day = 12; return cancel(1); }, async () => { day = 13; return await cancel(2); }],
  ["What is cancelled or unknown is refused.", ["isCancelled) refuse(…)", "no-such-booking"], () => cancel(1), () => cancel(9)],
];
"""


def side_by_side(project, rows, *, code=OFFICE):
    (project / "office.ts").write_text(code)
    (project / "sentences.ts").write_text(rows)
    return subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.ts", "office.ts"], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)


def questions(project, rows, **more):
    done = side_by_side(project, rows, **more)
    assert done.returncode == 0, done.stderr
    return asked(done)


def asked(done):
    """Without the questions about what no call gets to: see test_lines_that_no_call_reaches.py."""
    return [line for line in done.stdout.partition("To look at:\n")[2].splitlines() if "no call gets to" not in line.lower()]


def calls(done):
    """Each call with what it gave, in the order of the block."""
    return [call for line in re.split(r"\n {6}(?=\S)", done.stdout.partition("\n```\n")[0])[1:] for call in line.partition("\n\n")[0].split(" · ")]


def outcomes(done):
    return [re.split(" → ?", call, maxsplit=1)[1] for call in calls(done)]


def test_each_sentence_with_its_line_and_what_the_calls_gave(project):
    done = side_by_side(project, ROWS)
    assert done.stdout == """```text
The calls use:
  let day = 1
  const start = new Date(Date.UTC(2027, 2, 20))
  const { book, cancel, doorList } = openOffice(() => new Date(Date.UTC(2027, 2, day)))

`book` gives the number.
  :7  return bookings.length;
      book("Ben", 1000, start) → 1 · book("Ann", 1000, start) → 2

A booking without a name is refused.
  :5  if (student === "") refuse("no-name");
      book("", 1000, start) → throws no-name

The door list has a line for each student.
  :22  .map((booking) => booking.student)
      doorList() → Ben ↵ Ann

More than 7 days before the start all the money goes back, later half of it.
  :15  const daysToStart = (booking.start.getTime() - now().getTime()) / 86_400_000;
  :16  return daysToStart > 7 ? booking.price : booking.price / 2;
      day = 12; cancel(1) → 1000 · day = 13; cancel(2) → 500

What is cancelled or unknown is refused.
  :12  if (booking.isCancelled) refuse("already-cancelled");
  :11  const booking = bookings[number - 1] ?? refuse("no-such-booking");
      cancel(1) → throws already-cancelled · cancel(9) → throws no-such-booking

No sentence names what these lines decide: :21
```
"""
    assert done.returncode == 0


def test_a_function_that_gives_nothing_back(project):
    forgets = OFFICE.replace("    return bookings.length;\n", "    bookings.length;\n").replace("price: number, start: Date): number", "price: number, start: Date)")
    [question] = questions(project, ROWS.replace('"return bookings.length"', '"bookings.length;"'), code=forgets)
    assert question == "- `book` gives nothing back. Does the request say that it gives something?"


def test_calls_that_show_nothing(project):
    [question] = questions(project, ROWS.replace("() => doorList()", "() => { doorList(); }"))
    assert question == '- "The door list has a line for each …": its calls gave nothing. Can they end with something that shows what happened?'


@pytest.mark.parametrize("body, asks", [
    ("{ bookings.length; }", True), ("{ return; }", True), ("{ bookings.map((one) => { return one; }); }", True),
    ("{ return bookings.length; }", False), ("{ for (const one of bookings) return one.price; }", False), ("{ throw new Error(); }", False),
])
def test_which_functions_give_nothing_back(project, body, asks):
    """Only what a sentence names in code signs counts, with or without its values."""
    more = OFFICE.replace("  return { book,", f"  function count() {body}\n\n  return {{ count, book,")
    rows = ROWS.replace("`book` gives the number.", "`book` and `count()` give the number, and `bookings` is no function.")
    assert questions(project, rows, code=more) == (["- `count` gives nothing back. Does the request say that it gives something?"] if asks else [])


def test_two_functions_that_give_nothing_back(project):
    forgets = OFFICE.replace("    return bookings.length;\n", "").replace("function doorList(): string", "const doorList = (): void =>").replace("    return bookings\n", "    bookings\n").replace("price: number, start: Date): number", "price: number, start: Date)")
    rows = ROWS.replace('"return bookings.length"', '"bookings.push"').replace("The door list has", "`doorList` has")
    assert questions(project, rows, code=forgets)[0] == "- `book` and `doorList` give nothing back. Does the request say that they give something?"


def test_a_limit_that_no_call_tries(project):
    [question] = questions(project, ROWS.replace(", async () => { day = 13; return await cancel(2); }", ""))
    assert question == '- "More than 7 days before the start all …": no call stands exactly at the limit of `daysToStart > 7`.'


ONE_CALL = ROWS.replace(", async () => { day = 13; return await cancel(2); }", "")


def test_a_limit_is_asked_about_once_when_several_sentences_show_it(project):
    more = '  ["Later half of it.", "return daysToStart > 7"],\n];'
    [question] = questions(project, ONE_CALL.replace("];\n", more + "\n"))
    assert question == '- "More than 7 days before the start all …": no call stands exactly at the limit of `daysToStart > 7`.'
    assert questions(project, ONE_CALL.replace("];\n", more.replace('7"]', '7", () => { day = 13; return cancel(2); }]') + "\n")) == []


@pytest.mark.parametrize("both", ["[early, cancel(2)]", "{ early, late: cancel(2) }"])
def test_one_call_can_try_both_sides(project, both):
    rows = ONE_CALL.replace("async () => { day = 12; return cancel(1); }", f"async () => {{ day = 12; const early = await cancel(1); day = 13; return {both}; }}".replace("cancel(2)", "await cancel(2)"))
    assert questions(project, rows) == []


def test_a_value_that_is_not_there_is_an_outcome(project):
    for call in ["({ of: doorList(), note: undefined }).note", "doorList().split(',')[9]"]:
        assert questions(project, ROWS.replace("() => doorList()", f"() => {call}")) == [], call


def test_rounding_and_caps_are_limits_too(project):
    rounds = OFFICE.replace("daysToStart > 7 ? booking.price : booking.price / 2", "Math.min(booking.price, Math.ceil(daysToStart / 2) * 100)")
    once = ROWS.replace(", async () => { day = 13; return await cancel(2); }", "").replace("return daysToStart > 7", "return Math.min")
    asked = questions(project, once, code=rounds)
    assert [one.split("`")[1] for one in asked] == ["Math.ceil(daysToStart / 2)"]
    both = ROWS.replace("return daysToStart > 7", "return Math.min").replace("day = 12;", "day = 1;")
    assert questions(project, both, code=rounds) == []


def test_a_decision_that_no_sentence_names(project):
    """The reader learns where to look without help. The writer is not asked: it would change good code to get rid of the question."""
    without = "\n".join(line for line in ROWS.splitlines() if "without a name" not in line and "unknown" not in line)
    done = side_by_side(project, without)
    assert "\n\nNo sentence names what these lines decide: :5, :11, :12, :21\n```\n" in done.stdout


def test_only_the_decisions_that_are_new_in_a_file_that_was_there(project):
    (project / "office.ts").write_text(OFFICE.replace('    if (student === "") refuse("no-name");\n', ""))
    git(project, "init", "-q")
    git(project, "add", "-A")
    git(project, "commit", "-qm", "start")
    one_sentence = TOP + 'export default [["`book` gives the number.", "return bookings.length", () => book("Ben", 1000, start)]];'
    assert "\n\nNo sentence names what these lines decide: :5\n```\n" in side_by_side(project, one_sentence).stdout


def test_spaces_in_a_text_stay(project):
    done = side_by_side(project, TOP + 'export default [["One.", "return bookings.length", () => "a  b".length,\n  () => {\n    book("Ben", 1, start);\n    return book("Ann", 1, start);\n  }]];')
    assert '      "a  b".length → 4 · book("Ben", 1, start); book("Ann", 1, start) → 2\n' in done.stdout


def test_two_pieces_of_one_line_show_it_once(project):
    done = side_by_side(project, TOP + 'export default [["One.", ["return bookings", "bookings.length;"], () => book("Ben", 1, start)]];')
    assert done.stdout.count("return bookings.length;") == 1


def test_a_call_after_await_reads_as_one_chain(project):
    done = side_by_side(project, TOP + """const desk = async () => ({ book: (name: string) => ({ number: book(name, 1, start) }) });
export default [["One.", "return bookings.length", async () => (await desk()).book("Ben").number, async () => (await (await desk()).book("Ann")).number]];""")
    assert '      desk().book("Ben").number → 1 · desk().book("Ann").number → 2\n' in done.stdout


def test_a_date_is_as_short_as_it_can_be(project):
    done = side_by_side(project, TOP + """export default [["One.", "return bookings.length", () => new Date("2027-03-22"), () => ({ from: new Date("2027-03-22T10:30Z"), to: new Date("2027-03-22T10:30:00.001Z") }),
  () => ({ text: "2027-03-22T00:00:00.000Z", none: new Date("never") }), () => book("Ben", 1, start)]];""")
    assert outcomes(done) == [
        "2027-03-22", "{ from: 2027-03-22T10:30Z, to: 2027-03-22T10:30:00.001Z }", "{ text: '2027-03-22T00:00:00.000Z', none: Invalid Date }", "1",
    ]


def test_up_to_five_lines_stand_in_one(project):
    done = side_by_side(project, TOP + """const wall = (...lines: string[]) => lines.join("\\n");
export default [["One.", "return bookings.length", () => wall("Dry", "  80 g rice", "", "1 thing"), () => wall("1", "2", "3", "4", "5"), () => wall("1", "2", "3", "4", "5", "6"), () => wall("x".repeat(100), "y".repeat(100)), () => wall(""), () => book("Ben", 1, start)]];""")
    gave = outcomes(done)
    assert gave[:2] == ["Dry ↵   80 g rice ↵  ↵ 1 thing", "1 ↵ 2 ↵ 3 ↵ 4 ↵ 5"]
    assert gave[2].count("\n        | ") == 6 and gave[3].count("\n        | ") == 2
    assert gave[4] == "''"


def test_a_long_text_stands_there_as_it_looks(project):
    done = side_by_side(project, TOP + """const wall = (...lines: string[]) => lines.join("\\n");
export default [["One.", "return bookings.length", () => wall("To do", "1  Trek"), () => wall("To look at", "1  Trek, Ann", "", "Waiting for an answer", "2  Gazelle, Ben, since the day before yesterday", "", "Ready"), () => book("Ben", 1, start)]];""")
    assert """      wall("To do", "1  Trek") → To do ↵ 1  Trek
      wall("To look at", "1  Trek, Ann", "", "Waiting for an answer", "2  Gazelle, Ben, since the day before yesterday", "", "Ready") →
        | To look at
        | 1  Trek, Ann
        |
        | Waiting for an answer
        | 2  Gazelle, Ben, since the day before yesterday
        |
        | Ready
      book("Ben", 1, start) → 1
""" in done.stdout


def test_a_helper_that_is_the_whole_call_shows_what_it_does(project):
    """The reader has no other way to see it: the file with the helpers is gone by then."""
    done = side_by_side(project, TOP + """const afterCancelling = async () => {
  const number = book("Cy", 1000, start);
  await cancel(number);
  return doorList();
};
function twoBookings() { return [book("Ben", 1000, start), book("Ann", 1000, start)]; }
const list = () => doorList();
const longWay = () => { const names = ["Dee", "Eve"]; const numbers = names.map((name) => book(name, 1000, start)); numbers.push(1); numbers.push(2); numbers.push(3); numbers.push(4); return numbers.length; };
const of = (name: string) => book(name, 1000, start);
export default [["One.", "return bookings.length", twoBookings, async () => await afterCancelling(), () => list().length, () => longWay(), () => of("Lee")]];""")
    assert calls(done) == [
        'book("Ben", 1000, start) → 1', 'book("Ann", 1000, start) → 2',
        'const number = book("Cy", 1000, start); cancel(number); doorList() → Ben ↵ Ann',
        "list().length → 7", 'longWay(), of("Lee") → 6',
    ]


def test_code_that_stands_nowhere_or_twice(project):
    assert '- "`book` gives the number.": `return bookings.size` stands nowhere.' in questions(project, ROWS.replace("return bookings.length", "return bookings.size"))
    [question] = questions(project, ROWS.replace("\n];", '\n  ["Something is given back.", "return"],\n];'))
    assert question == '- "Something is given back.": `return` stands in 4 places (:7, :16, :20, …). Give a longer piece of the line.'


def test_a_piece_in_several_places_is_looked_up_where_the_call_goes(project):
    """`return` alone stands in every function: the call says which one is meant."""
    done = side_by_side(project, ROWS.replace("return bookings.length", "return "))
    assert "\n\n`book` gives the number.\n  :7  return bookings.length;\n      book(" in done.stdout and asked(done) == []


def test_a_sentence_that_two_places_do(project):
    """Nothing says which of the two is meant, so the reader sees both. What reads the same stands there once."""
    twice = OFFICE.replace("    const booking = bookings", '    if (number < 1) refuse("no-such-booking");\n    const booking = bookings').replace("  function doorList", '  function show(number: number) {\n    if (number < 1) refuse("no-such-booking");\n  }\n\n  function doorList')
    done = side_by_side(project, TOP + 'export default [["Unknown is unknown.", \'"no-such-booking"\', () => cancel(0), () => cancel(1)], ["Below 1 is refused.", "number < 1"], ["Both.", "bookings["]];', code=twice)
    assert """Below 1 is refused.
  :11, :21  if (number < 1) refuse("no-such-booking");
""" in done.stdout
    assert """Unknown is unknown.
  :11  if (number < 1) refuse("no-such-booking");
  :12  const booking = bookings[number - 1] ?? refuse("no-such-booking");
      cancel(0)""" in done.stdout


def test_a_piece_that_stands_twice_in_one_line(project):
    done = side_by_side(project, TOP + 'export default [["More than 7 days.", "booking.price", () => cancel(1), () => cancel(2)]];')
    assert "\n  :16  return daysToStart > 7 ? booking.price : booking.price / 2;\n" in done.stdout


def test_an_outcome_that_is_more_than_a_reader_takes_in(project):
    done = side_by_side(project, TOP + """export default [["One.", "return bookings.length", () => [book("Ben", 1, start), Array(80).fill(1)].flat(), () => [doorList(), "x".repeat(500)][1],
  () => [doorList(), Response.json({ list: "y".repeat(500), last: true })][1], () => [doorList(), Array(30).fill("a line of the wall").join("\\n")][1], () => [doorList(), Array(30).fill({ name: "Ben", place: "the first row" })][1]]];""")
    [numbers, text, answer, wall, things] = outcomes(done)
    assert numbers == f"[ {'1, ' * 12}... 69 more items ]"
    assert text == "x" * 160 + " …" and answer == f"200 {{ list: '{'y' * 60}'... 440 more characters, last: true }}"
    assert wall.count("        | a line of the wall\n") == 20 and wall.endswith("        | … 10 more lines")
    assert things.count("{ name: 'Ben', place: 'the first row' }") == 12 and things.endswith("        |   ... 18 more items ]")
    assert asked(done) == []


def used(project, rows):
    done = side_by_side(project, rows)
    assert done.returncode == 0, done.stderr
    return done.stdout.partition("The calls use:\n")[2].partition("\n\n")[0].splitlines()


def test_the_block_shows_what_the_calls_use(project):
    """A reader who sees `priceOf(cheap) → 50` cannot check it without `cheap`."""
    rows = """import { openOffice } from "./office.ts";
const spring = new Date("2027-03-20");
const cheap = {
  student: "Ben",
  price: 50,
};
const half = (one: { price: number }) => ({ ...one, price: one.price / 2 });
const notUsed = { student: "Zed", price: 1 };
let spoken: string | undefined;
function office(day = 1) {
  const { book, cancel, doorList } = openOffice(() => new Date(Date.UTC(2027, 2, day)));
  book("Ann", 1000, new Date("2027-03-19"));
  return { book, cancel, doorList, cheap: "is only a name in here", put: (one: typeof cheap) => book(one.student, one.price, spring) };
}
export default [["One.", "return bookings.length", () => office().put(half(cheap)), () => { spoken = "yes"; return office(9).put(cheap); }]];"""
    assert used(project, rows) == [
        '  const cheap = { student: "Ben", price: 50 }',
        "  const half = (one: { price: number }) => ({ ...one, price: one.price / 2 })",
        "  function office(day = 1) { … }",
    ]


def test_a_value_that_does_not_fit_in_a_line_keeps_its_own_lines(project):
    """Four courses in one line of 330 signs: a reader had to scroll to the last of them."""
    students = """const students = [
  { name: "Ann Lee", price: 1000, start, isMember: true, lastVisit: "2027-01-05" },
  { name: "Ben Ray", price: 500, start, isMember: false, lastVisit: "2027-01-07" },
]"""
    rows = TOP + students + """;
export default [["One.", "return bookings.length", () => students.map(({ name, price }) => book(name, price, start)).length]];"""
    assert used(project, rows)[3:] == [f"  {line}" for line in students.splitlines()]
    described = subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "--pull-request", "sentences.ts", "office.ts"], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert f"\n{students}\n```\n" in described.stdout


def test_a_value_that_is_only_spread_is_used_too(project):
    rows = TOP + """const eve = { student: "Eve", price: 40 };
const priceOf = (one: { price: number }) => one.price;
export default [["One.", "return bookings.length", () => book("Ben", priceOf({ ...eve, price: 50 }), start), () => [{ priceOf: 1 }].map((one) => one.priceOf).length + book("Ann", 1, start)]];"""
    assert '  const eve = { student: "Eve", price: 40 }' in used(project, rows)


def test_values_are_shown_in_full_and_what_only_helps_in_short(project):
    names = ", ".join(f'"Student {n}"' for n in range(25))
    desk = "{ put(name: string) { const number = book(name, 1, start); if (number > 1000) throw new Error('too many'); return `${name} has the number ${number}, and the list has ${doorList().length} signs`; } }"
    rows = TOP + f"""const names = [{names}];
const desk = {desk};
const wall = "{'x' * 500}";
export default [["One.", "return bookings.length", () => names.map((name) => book(name, 1, start)).length, () => desk.put(wall)]];"""
    [shown_names, shown_desk, shown_wall] = used(project, rows)[3:]
    assert shown_names == f"  const names = [{names}]"
    assert shown_desk == f"  const desk = {desk}"[:162] + " …"
    assert shown_wall == f'  const wall = "{"x" * 500}'[:162] + " …"


def test_a_long_list_of_values_is_shown_in_its_lines(project):
    students = "const students = [\n" + "".join(f'  {{ name: "Student {n}", price: {n}00, lastVisit: "2027-01-0{n}", isMember: false }},\n' for n in range(1, 10)) + "]"
    rows = TOP + students + """;
export default [["One.", "return bookings.length", () => students.map(({ name, price }) => book(name, price, start)).length]];"""
    assert used(project, rows)[3:] == [f"  {line}" for line in students.splitlines()]


def test_what_a_shown_line_uses_is_shown_too(project):
    rows = TOP + """const eve = "Eve";
const names = [eve, "Fay"];
const all = () => names.map((name) => book(name, 1, start)).length;
export default [["One.", "return bookings.length", () => all() + 1, () => all() + 2]];"""
    assert used(project, rows) == [
        "  let day = 1", "  const start = new Date(Date.UTC(2027, 2, 20))", "  const { book, cancel, doorList } = openOffice(() => new Date(Date.UTC(2027, 2, day)))",
        '  const eve = "Eve"', '  const names = [eve, "Fay"]', "  const all = () => names.map((name) => book(name, 1, start)).length",
    ]


def test_calls_that_use_nothing(project):
    rows = 'import { openOffice } from "./office.ts";\nexport default [["One.", "return bookings.length", () => openOffice(() => new Date(0)).doorList(), () => openOffice(() => new Date(0)).book("Ben", 1, new Date(0))]];'
    assert side_by_side(project, rows).stdout.startswith("```text\nOne.\n")


def test_the_same_start_of_two_calls_stands_there_once(project):
    begins = 'const { book, cancel } = openOffice(() => new Date("2027-03-01")); book("Ben", 1000, start);'
    done = side_by_side(project, TOP + f"""export default [["One.", "return bookings.length", () => {{ {begins} return book("Ann", 1, start); }}, () => {{ {begins} cancel(1); return book("Cy", 2, start); }}],
  ["Two.", "return bookings.length", () => {{ {begins} return book("Dee", 3, start); }}, () => {{ day = 2; return book("Eve", 4, start); }}, () => {{ day = 2; return book("Fay", 5, start); }}]];""")
    assert """
      const { book, cancel } = openOffice(() => new Date("2027-03-01")); book("Ben", 1000, start); book("Ann", 1, start)
        → 2
      …; cancel(1); book("Cy", 2, start) → 2
""" in done.stdout
    assert """
      const { book, cancel } = openOffice(() => new Date("2027-03-01")); book("Ben", 1000, start); book("Dee", 3, start)
        → 2
      day = 2; book("Eve", 4, start) → 1 · day = 2; book("Fay", 5, start) → 2
""" in done.stdout


def test_a_type_with_the_name_of_the_call_is_no_helper(project):
    done = side_by_side(project, TOP + """type Desk = { doorList(): string; book(): number };
const desk: Desk = { doorList, book: () => book("Ben", 1, start) };
export default [["One.", "return bookings.length", () => desk.book(), () => doorList()]];""")
    assert "      desk.book() → 1 · doorList() → Ben\n" in done.stdout, done.stderr


LINKS = """const link = (name: string, visits: number) => ({ name, url: `https://example.com/${name}`, endsAt: "2027-03-02T10:00:00.000Z", visits });
const byVisits = [link("menu", 2), link("bar", 1), link("cat", 1)];
"""


def test_a_long_outcome_has_a_line_for_each_thing(project):
    """`[ { … }, { … } ]` hid the order that the sentence speaks about, and a cut at the end hid the last of them."""
    done = side_by_side(project, TOP + LINKS + """export default [["One.", "return bookings.length", () => byVisits, () => ({ links: byVisits, problems: ["line 3"] }), () => Response.json(byVisits, { headers: { "Retry-After": "60" } }), () => book("Ben", 1, start)]];""")
    things = """[ { name: 'menu', url: 'https://example.com/menu', endsAt: '2027-03-02T10:00:00.000Z', visits: 2 },
        |   { name: 'bar', url: 'https://example.com/bar', endsAt: '2027-03-02T10:00:00.000Z', visits: 1 },
        |   { name: 'cat', url: 'https://example.com/cat', endsAt: '2027-03-02T10:00:00.000Z', visits: 1 } ]"""
    assert outcomes(done) == [
        f"\n        | {things}",
        "\n        | { links:\n        |    " + things.replace("|   {", "|      {") + ",\n        |   problems: [ 'line 3' ] }",
        f"\n        | 200 Retry-After: 60\n        | {things}",
        "1",
    ]


def test_a_long_outcome_that_came_before(project):
    done = side_by_side(project, TOP + LINKS + """export default [["One.", "return bookings.length", () => byVisits], ["Two.", "return bookings.length", () => byVisits.slice(), () => book("Ben", 1, start)]];""")
    assert outcomes(done)[1:] == ["the same as above", "1"]


def test_no_line_is_wider_than_a_page_when_it_can_go_on_below(project):
    """A reader had to scroll to what came out."""
    sentence = "The door list has a line for each student whose booking is not cancelled, in the order in which the bookings were made at the desk of the office."
    booked = 'for (const name of ["Ben", "Ann", "Cy", "Dee", "Eve", "Flo", "Gus", "Hal"]) book(name, 1000, start); return doorList()'
    done = side_by_side(project, TOP + f"""export default [["{sentence}", "return bookings.length", () => {{ {booked}; }}, () => book("Ben", 1, start)]];""")
    assert done.stdout.partition("\n\n")[2].partition("\n\n")[0] == """The door list has a line for each student whose booking is not cancelled, in the order in which the bookings were made
at the desk of the office.
  :7  return bookings.length;
      for (const name of ["Ben", "Ann", "Cy", "Dee", "Eve", "Flo", "Gus", "Hal"]) book(name, 1000, start); doorList() →
        | Ben
        | Ann
        | Cy
        | Dee
        | Eve
        | Flo
        | Gus
        | Hal
      book("Ben", 1, start) → 9"""


def test_an_outcome_that_does_not_fit_beside_its_call_stands_below_it(project):
    done = side_by_side(project, TOP + """const fixtures = (...names: string[]) => names.join(", ");
export default [["One.", "return bookings.length", () => fixtures("the first of the matches", "the second of the matches", "the third one"), () => { book("Ben", 1, start); cancel(1); book("Ann", 1, start); book("Cy", 1, start); book("Dee", 1, start); return book("x".repeat(90), 1, start).toString().padEnd(40, "."); }]];""")
    assert """
      fixtures("the first of the matches", "the second of the matches", "the third one")
        → the first of the matches, the second of the matches, the third one
      book("Ben", 1, start); cancel(1); book("Ann", 1, start); book("Cy", 1, start); book("Dee", 1, start);
      book("x".repeat(90), 1, start).toString().padEnd(40, ".") → 5.......................................
""" in done.stdout


def test_each_thing_of_a_list_stands_with_what_it_gave(project):
    """`[ 'Ben', 2, true ]` made the reader count positions."""
    done = side_by_side(project, TOP + """export default [
      ["One.", "return bookings.length", async () => { const first = book("Ben", 1, start); return [first, await cancel(1), doorList() === ""]; }],
      ["Two.", "return daysToStart > 7", () => [cancel(9).catch(() => "no"), Response.json({ id: 1 })]],
      ["Three.", 'student === ""', () => [book("Ann", 1, start), book("", 1, start)]],
      ["Four.", ".join", () => [...doorList().split("\\n"), "end"]],
    ];""")
    assert """      const first = book("Ben", 1, start); first → 1 · cancel(1) → 1 · doorList() === "" → true\n""" in done.stdout
    assert """      cancel(9).catch(() => "no") → no · Response.json({ id: 1 }) → 200 {"id":1}\n""" in done.stdout
    assert '      [book("Ann", 1, start), book("", 1, start)] → throws no-name\n' in done.stdout
    assert """      [...doorList().split("\\n"), "end"] → [ 'Ann', 'end' ]\n""" in done.stdout


def test_one_thing_of_a_list_fails_while_another_is_still_on_its_way(project):
    done = side_by_side(project, TOP + """const slow = () => new Promise((done) => setTimeout(done, 30, book("Ben", 1, start)));
export default [["One.", "return bookings.length", () => [slow(), cancel(9)]]];""")
    assert "      [slow(), cancel(9)] → throws no-such-booking\n" in done.stdout, done.stderr


def test_a_long_way_to_a_call_goes_over_several_lines(project):
    long = '() => { const { book } = openOffice(() => new Date(Date.UTC(2027, 2, 1))); book("Ben", 1000, start); book("Ann", 1000, start); return book("Dee", 1000, start); }'
    done = side_by_side(project, ROWS.replace("() => doorList()", long))
    assert """
      const { book } = openOffice(() => new Date(Date.UTC(2027, 2, 1))); book("Ben", 1000, start); book("Ann", 1000, start);
      book("Dee", 1000, start) → 3
""" in done.stdout
    assert asked(done) == []


def test_a_call_that_a_formatter_broke_up_stands_in_one_line(project):
    done = side_by_side(project, TOP + """export default [["One.", "return bookings.length", () => book(
  ["Ben", "Ann"].at(
    0,
  )!,
  { price: 1,
    of: [
      1,
    ],
  }.price,
  start,
)]];""")
    assert '      book(["Ben", "Ann"].at(0)!, { price: 1, of: [1] }.price, start) → 1\n' in done.stdout


def test_one_long_step_stays_in_its_line(project):
    names = ", ".join(f'"Student {n}"' for n in range(20))
    done = side_by_side(project, ROWS.replace("() => doorList()", f"() => [{names}].map((name) => book(name, 1, start)).length"))
    assert f"      [{names}].map((name) => book(name, 1, start)).length\n        → 20\n" in done.stdout
    assert asked(done) == []


def test_an_outcome_that_was_made_before(project):
    """`fee` alone does not tell the reader what was asked for."""
    before = "const number = book('Eve', 1000, start);\nconst fee = { of: number };\n"
    [question] = questions(project, ROWS.replace("export default", before + "export default").replace("() => doorList()", "() => fee.of.toFixed(2)"))
    assert question == '- "The door list has a line for each …": `fee.of.toFixed(2)` does not say what was called. Can the call itself stand there?'


@pytest.mark.parametrize("call", ["office.doorList()", "wall()", "inspect(1)", "<Wall />"])
def test_a_call_may_go_through_an_object_a_helper_or_a_package(project, call):
    helpers = 'const office = { doorList };\nconst wall = () => doorList();\nfunction Wall() { return doorList(); }\nconst h = (what: () => unknown) => what();\n'
    (project / "tsconfig.json").write_text('{"compilerOptions": {"module": "esnext", "moduleResolution": "bundler", "jsx": "react", "jsxFactory": "h"}}')
    (project / "office.ts").write_text(OFFICE)
    (project / "sentences.tsx").write_text('import { inspect } from "node:util";\n' + ROWS.replace("export default", helpers + "export default").replace("() => doorList()", f"() => {call}"))
    done = subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.tsx", "office.ts"], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert f"      {call} → " in done.stdout and asked(done) == [], done.stderr


def test_a_row_without_a_call(project):
    """The line may say it all. A limit is easily wrong by one, so somebody has to try it."""
    assert questions(project, ROWS.replace(", () => doorList()", "")) == []
    [question] = questions(project, ROWS.replace(""",
    async () => { day = 12; return cancel(1); }, async () => { day = 13; return await cancel(2); }""", "").replace("() => cancel(1)", "() => { cancel(1); cancel(1); }"))
    assert question == '- "More than 7 days before the start all …": no call stands exactly at the limit of `daysToStart > 7`.'


def test_sentences_that_stand_there_before_the_code(project):
    first = ROWS.replace('"return bookings.length", ', "").replace("""'student === ""', """, "")
    done = side_by_side(project, first)
    assert done.stdout.partition("\n\n")[2].startswith("""`book` gives the number.
      book("Ben", 1000, start) → 1 · book("Ann", 1000, start) → 2

A booking without a name is refused.
      book("", 1000, start) → throws no-name

The door list has a line for each student.
  :22  .map(""")
    assert done.stdout.partition("To look at:\n")[2].splitlines() == ['- 2 sentences have no line yet, such as "`book` gives the number.": put a piece of its line behind each.']


@pytest.mark.parametrize("rows", ["", 'export default [["One.", "return bookings.length"], () => book("Ben", 1, start)];', 'export default ["One.", "return bookings.length"];', 'export default { "One.": "return bookings.length" };'])
def test_a_file_without_rows(project, rows):
    done = side_by_side(project, TOP + rows)
    assert (done.returncode, done.stdout) == (2, "")
    assert done.stderr == 'sentences.ts has no rows, one for each sentence: export default [["The sentence.", "a piece of its line", () => cancel(1)]];\n'


def test_calls_in_any_layout(project):
    done = side_by_side(project, TOP + """export default [["One.", "return bookings.length", ()=>book("Ben",
      1000, start), async()=>{return cancel(1)}, () => { cancel(1); }, () => ({ ...[1] })]];""")
    assert done.stdout.partition("\n\nOne.\n")[2].splitlines()[1] == "      book(\"Ben\", 1000, start) → 1 · cancel(1) → 1000 · cancel(1) → nothing · ({ ...[1] }) → { '0': 1 }"


def test_a_response_shows_its_status_and_body(project):
    done = side_by_side(project, TOP + 'export default [["One.", "return bookings.length", () => Response.json({ id: 1 }, { status: 201 }), () => new Response(null, { status: 204 })]];')
    assert outcomes(done) == ['201 {"id":1}', "204"]


def test_a_response_shows_the_headers_that_the_code_has_set(project):
    done = side_by_side(project, TOP + """export default [["One.", "return bookings.length",
      () => new Response(null, { status: 302, headers: { Location: "https://example.com/menu" } }),
      () => Response.json({ reason: "too-many" }, { status: 429, headers: { "Retry-After": "60" } })]];""")
    assert outcomes(done) == ["302 Location: https://example.com/menu", '429 Retry-After: 60 {"reason":"too-many"}']


def test_a_call_that_breaks(project):
    [question] = questions(project, ROWS.replace("() => doorList()", "() => doorList().length()"))
    assert question.startswith('- "The door list has a line for each …": `doorList().length()` breaks: TypeError')


def test_a_project_that_node_alone_cannot_run(project):
    """No file endings, an alias of tsconfig, an enum, a type that is imported like a value, a constructor that makes fields, and JSX."""
    (project / "tsconfig.json").write_text('{"compilerOptions": {"module": "esnext", "moduleResolution": "bundler", "paths": {"@/*": ["./src/*"]}, "jsx": "react", "jsxFactory": "h"}}')
    (project / "src/shared").mkdir(parents=True)
    (project / "src/shared/kinds.ts").write_text('export enum Kind { Book = "book" }\nexport type Loan = { kind: Kind; days: number };\n')
    (project / "src/desk.ts").write_text("""import { Kind, Loan } from "@/shared/kinds";
export class Desk {
  constructor(private readonly days: number) {}
  lend(): Loan { return { kind: Kind.Book, days: this.days }; }
}
""")
    (project / "src/card.tsx").write_text("""const h = (tag: string, props: unknown, ...children: unknown[]) => `<${tag}>${children.join("")}</${tag}>`;
export const Card = ({ days }: { days: number }) => <p>{days} days</p>;
""")
    (project / "sentences.tsx").write_text("""import { Desk } from "./src/desk";
import { Card } from "@/card";
export default [
  ["A book is lent for 21 days.", "lend(): Loan", () => new Desk(21).lend().days],
  ["The card says for how long.", "<p>", () => Card({ days: 21 })],
];
""")
    done = subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.tsx", "src/desk.ts", "src/card.tsx"], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert "new Desk(21).lend().days → 21\n" in done.stdout, done.stderr
    assert "Card({ days: 21 }) → <p>21 days</p>\n" in done.stdout


def test_a_call_stands_there_as_it_was_written(project):
    done = side_by_side(project, TOP + 'const twice = (call: () => unknown) => [call(), call()];\nexport default [["One.", "return bookings.length", () => twice(() => book("Ben" as string, 1_000, start))]];')
    assert 'twice(() => book("Ben" as string, 1_000, start)) → [ 1, 2 ]' in done.stdout


def test_code_that_cannot_run(project):
    done = side_by_side(project, 'import { lost } from "./nowhere";\nexport default [["One.", "One", () => lost()]];')
    assert done.returncode == 2
    assert "cannot run" in done.stderr and "nowhere" in done.stderr


def test_a_project_whose_options_stand_in_another_file_and_keep_jsx(project):
    """As a new Vite project has it: `tsconfig.json` only names others, and JSX is left to the bundler."""
    (project / "tsconfig.json").write_text('{"files": [], "references": [{"path": "./tsconfig.app.json"}, {"path": "./server"}]}')
    (project / "tsconfig.app.json").write_text('{"compilerOptions": {"module": "esnext", "moduleResolution": "bundler", "paths": {"~/*": ["./src/*"]}, "jsx": "preserve", "jsxImportSource": "tiny"}}')
    (project / "server").mkdir()
    (project / "server/tsconfig.json").write_text('{"compilerOptions": {"module": "esnext"}}')
    (project / "node_modules/tiny").mkdir()
    (project / "node_modules/tiny/package.json").write_text('{"name": "tiny", "type": "module", "exports": {"./jsx-runtime": "./jsx.js"}}')
    (project / "node_modules/tiny/jsx.js").write_text("export const jsx = (tag, { children }) => `<${tag}>${children}</${tag}>`;\n")
    (project / "src").mkdir()
    (project / "src/card.tsx").write_text("export const Card = ({ name }: { name: string }) => <p>{name}</p>;\n")
    (project / "sentences.ts").write_text('import { Card } from "~/card";\nexport default [["The card shows the name.", "<p>", () => Card({ name: "Ann" })]];\n')
    done = subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.ts", "src/card.tsx"], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert 'Card({ name: "Ann" }) → <p>Ann</p>' in done.stdout, done.stderr


@pytest.mark.parametrize("package", ["typescript", "typescript-7"])
@pytest.mark.parametrize("tsc", ["node_modules/.bin/tsc", "bin/tsc"])
def test_a_project_in_plain_javascript(tmp_path, package, tsc):
    """It has no `typescript`. One for a single run (`pnpm --package=typescript -c dlx`) or one for the whole computer stands on the path."""
    installed = tmp_path / "tools" / ("lib/" if tsc.startswith("bin") else "") / "node_modules/typescript"
    installed.parent.mkdir(parents=True)
    installed.symlink_to((SKILL / "tests/project/node_modules" / package).resolve())
    command = tmp_path / "tools" / tsc
    command.parent.mkdir(parents=True, exist_ok=True)
    if tsc.startswith("bin"):
        (installed.parents[1] / "tsc.js").write_text("")
        command.symlink_to(installed.parents[1] / "tsc.js")
    else:
        command.write_text("#!/bin/sh\n")
    (tmp_path / "plain").mkdir()
    (tmp_path / "plain/package.json").write_text('{"type": "module"}')
    (tmp_path / "plain/price.js").write_text("export const price = (count) => (count > 10 ? 5 : 7) * count;\n")
    (tmp_path / "plain/sentences.js").write_text('import { price } from "./price.js";\nexport default [["More than 10 cost 5 each.", "count > 10", () => price(10), () => price(11)]];\n')
    env = {**os.environ, "PATH": f"{command.parent}:{os.environ['PATH']}"}
    done = subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.js", "price.js"], cwd=tmp_path / "plain", env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert "      price(10) → 70 · price(11) → 55\n" in done.stdout, done.stderr


@pytest.mark.parametrize("version, says", [("", "typescript is not installed in this project, so nothing was checked. For one run, and without a change here: pnpm --package=typescript -c dlx 'node "), ("7.0.2", "TypeScript 7.0.2 gives scripts no way to read code")])
def test_a_project_without_a_typescript_that_can_be_asked(tmp_path, version, says):
    (tmp_path / "package.json").write_text('{"name": "sample"}')
    if version:
        (tmp_path / "node_modules/typescript").mkdir(parents=True)
        (tmp_path / "node_modules/typescript/package.json").write_text('{"name": "typescript", "exports": {".": "./version.cjs"}}')
        (tmp_path / "node_modules/typescript/version.cjs").write_text(f'exports.version = "{version}";\n')
    done = subprocess.run(["node", str(SKILL / "scripts/readable.mjs"), "a.ts"], cwd=tmp_path, env={**os.environ, "PATH": str(Path(shutil.which("node")).parent)}, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert (done.returncode, done.stdout) == (2, "")
    assert says in done.stderr
