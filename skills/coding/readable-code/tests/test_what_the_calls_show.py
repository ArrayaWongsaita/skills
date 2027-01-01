"""Has a call shown each limit, order, filter and rounding at work? An outcome that would look the same without a line says nothing about it."""

import json
import subprocess

import pytest

from conftest import SKILL

GOODS = """type Good = { name: string; price: number; count: number };

export function priceList(goods: Good[]): string {
  return goods
    .filter((good) => good.count > 0)
    .toSorted((a, b) => b.price - a.price || a.name.localeCompare(b.name))
    .map((good) => `${good.name} ${Math.ceil(good.price * 1.5)}`)
    .join("\\n");
}

export function shipping(total: number): number {
  return total >= 1000 ? 0 : Math.max(50, total / 10);
}
"""
TOP = """import { priceList, shipping } from "./goods.ts";
const good = (name: string, price: number, count = 1) => ({ name, price, count });
"""
SOLD_OUT = ("What is sold out is left out.", "good.count > 0", 'priceList([good("Pen", 10), good("Cup", 20, 0)])')
ORDER = ("The dearest stands first, and what costs the same stands by name.", "b.price - a.price", 'priceList([good("Cup", 10), good("Bag", 10), good("Pen", 20)])')
ROUNDED = ("A price has 50 percent on top, rounded up.", "Math.ceil", 'priceList([good("Pen", 5)])')
SHIPPING = ("From 1000 on it costs nothing, and else a tenth, but at least 50.", "total >= 1000", "[shipping(1000), shipping(900), shipping(100)]")


def show(project, *rows, code=GOODS, top=TOP, name="goods.ts"):
    (project / name).write_text(code)
    written = [f"  [{', '.join([repr(sentence), repr(piece), *(f'() => {call}' for call in calls)])}],\n" for sentence, piece, *calls in rows]
    (project / "sentences.ts").write_text(f"{top}export default [\n{''.join(written)}];\n")
    return subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.ts", name], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)


def asked(project, *rows, **more):
    """Without the questions about what no call gets to: see test_lines_that_no_call_reaches.py."""
    done = show(project, *rows, **more)
    assert done.returncode == 0, done.stderr
    return [line for line in done.stdout.partition("To look at:\n")[2].splitlines() if "no call gets to" not in line.lower()]


def test_calls_that_show_everything(project):
    done = show(project, SOLD_OUT, ORDER, ROUNDED, SHIPPING)
    assert "To look at" not in done.stdout and "No call shows" not in done.stdout, done.stdout
    assert "Pen 30 ↵ Bag 15 ↵ Cup 15" in done.stdout


def with_calls(row, *calls):
    return (*row[:2], *calls)


@pytest.mark.parametrize("goods, same_without", [
    ('good("Bag", 20), good("Cup", 10)', ["b.price - a.price", "a.name.localeCompare(b.name)"]),
    ('good("Bag", 10), good("Pen", 20)', ["a.name.localeCompare(b.name)"]),
    ('good("Cup", 10), good("Bag", 20)', ["b.price - a.price", "a.name.localeCompare(b.name)"]),
    ('good("Cup", 10), good("Bag", 10), good("Ant", 20)', ["b.price - a.price"]),
    ('good("Bag", 10), good("Cup", 10), good("Pen", 20)', ["a.name.localeCompare(b.name)"]),
    ('good("Pen", 10)', ["b.price - a.price", "a.name.localeCompare(b.name)"]),
])
def test_an_order_whose_outcome_is_the_same_without_one_of_its_rules(project, goods, same_without):
    """`Bag 20, Cup 10` proves nothing about the price: by name they stand in the same order."""
    start = '- "The dearest stands first, and what costs the …": its calls would look the same without'
    assert asked(project, with_calls(ORDER, f"priceList([{goods}])")) == [f"{start} `{rule}`. Give them something where it matters." for rule in same_without]


def test_an_order_with_one_rule(project):
    by_price = GOODS.replace(" || a.name.localeCompare(b.name)", "")
    row = (ORDER[0], ".toSorted", 'priceList([good("Pen", 20), good("Cup", 10)])')
    assert asked(project, row, code=by_price) == [
        '- "The dearest stands first, and what costs the …": its calls would look the same without `.toSorted((a, b) => b.price - a.price)`. Give them something where it matters.',
    ]
    assert asked(project, with_calls(row, 'priceList([good("Cup", 10), good("Pen", 20)])'), code=by_price) == []


def test_a_filter_that_leaves_nothing_out(project):
    named = GOODS.replace("(good) => good.count > 0", "isThere").replace("export function priceList", "const isThere = (good: Good) => Boolean(good.count);\n\nexport function priceList")
    [question] = asked(project, (SOLD_OUT[0], ".filter", 'priceList([good("Pen", 10)])'), code=named)
    assert question == '- "What is sold out is left out.": its calls would look the same without `.filter(isThere)`. Give them something where it matters.'
    assert asked(project, (SOLD_OUT[0], ".filter", SOLD_OUT[2]), code=named) == []


def test_a_rounding_that_gets_whole_numbers(project):
    [question] = asked(project, with_calls(ROUNDED, 'priceList([good("Pen", 10)])'))
    assert question == '- "A price has 50 percent on top, rounded …": its calls would look the same without `Math.ceil(good.price * 1.5)`. Give them something where it matters.'


@pytest.mark.parametrize("call, says", [
    ("[shipping(1200), shipping(900), shipping(100)]", "no call stands exactly at the limit of `total >= 1000`."),
    ("shipping(1000)", "every call stands on the same side of `total >= 1000`."),
    ("[shipping(1000), shipping(900)]", "every call stands on the same side of `Math.max(50, total / 10)`."),
])
def test_a_limit_that_the_calls_do_not_try(project, call, says):
    assert f'- "From 1000 on it costs nothing, and else …": {says}' in asked(project, with_calls(SHIPPING, call))


def test_a_question_inside_of_another_is_enough(project):
    """A call with nothing at the limit answers for the filter too."""
    assert asked(project, with_calls(SOLD_OUT, 'priceList([good("Pen", 10)])')) == ['- "What is sold out is left out.": no call stands exactly at the limit of `good.count > 0`.']


def test_a_sentence_without_a_call_when_another_one_shows_its_line(project):
    everything = ("The price list.", "export function priceList", 'priceList([good("Cup", 10), good("Bag", 10), good("Pen", 25), good("Ink", 5, 0)])')
    assert asked(project, everything, SOLD_OUT[:2], ORDER[:2], ROUNDED[:2]) == []
    assert asked(project, with_calls(everything, 'priceList([good("Pen", 10)])', "shipping(900)"), ORDER[:2], SHIPPING[:2]) == [
        '- "The dearest stands first, and what costs the …": no call shows what `b.price - a.price` does.',
        '- "The dearest stands first, and what costs the …": no call shows what `a.name.localeCompare(b.name)` does.',
        '- "From 1000 on it costs nothing, and else …": no call stands exactly at the limit of `total >= 1000`.',
        '- "From 1000 on it costs nothing, and else …": every call stands on the same side of `Math.max(50, total / 10)`.',
    ]


def test_a_call_has_to_show_its_own_sentence(project):
    """The reader compares a sentence with the calls below it. A limit is tried once for all sentences."""
    weak = with_calls(ORDER, 'priceList([good("Pen", 20), good("Cup", 10)])')
    assert [line.split("`")[1] for line in asked(project, ("The price list.", "export function priceList", ORDER[2]), weak)] == ["a.name.localeCompare(b.name)"]
    assert asked(project, ("Shipping.", "export function shipping", SHIPPING[2]), with_calls(SHIPPING, "shipping(2000)")) == []


def test_several_sentences_about_one_order(project):
    """What the calls of one do not show, those of the other may."""
    by_price, by_name = [with_calls(("The dearest stands first.", ORDER[1]), 'priceList([good("Ant", 10), good("Pen", 20)])'), with_calls(("And then by name.", "a.name.localeCompare"), 'priceList([good("Cup", 10), good("Bag", 10)])')]
    assert asked(project, by_price, by_name) == []


def test_the_reader_learns_which_lines_no_call_shows(project):
    done = show(project, with_calls(SHIPPING, "shipping(2000)", "shipping(900)"), with_calls(ORDER, 'priceList([good("Pen", 10)])'), ROUNDED)
    assert done.stdout.partition("```\n\nTo look at:")[0].endswith("\n\nNo call shows what these lines do: :6, :12\n\nNo sentence names what these lines decide: :5\n"), done.stdout


def test_a_piece_over_two_lines(project):
    row = ("The dearest stands first.", "good.count > 0)\\n .toSorted", 'priceList([good("Pen", 10), good("Cup", 20, 0)])')
    assert [line.split("`")[1] for line in asked(project, tuple(part.replace("\\n", "\n") for part in row))] == ["b.price - a.price", "a.name.localeCompare(b.name)"]


def test_texts_that_are_compared_have_no_limit(project):
    by_text = GOODS.replace("a.name.localeCompare(b.name)", "(a.name < b.name ? -1 : 1)")
    assert asked(project, with_calls(ORDER, 'priceList([good("Cup", 10), good("Pen", 20)])'), code=by_text) == []


ODD = """"use strict";
class Shelf extends Array<number> {
  filter(keep: (one: number) => boolean): any { return super.filter(keep); }
}
const none: { list?: number[]; of?: { list: number[] } } = {};
const people = [{ age: 9 }, { age: 5, name: "Ben" }, { age: 5, name: "Al" }, { age: 7 }] as { age: number; name: string }[];
export const early = [3, 1, 2].toSorted((a, b) => a - b);

class Named { constructor(readonly name: string) {} }
class Own extends Named { constructor() { super("own") } }
function* counting() { const got: number = yield 1; yield got * 2; yield* [7]; }
const steps = { said: [] as string[], say(what: string) { this.said.push(what); return this; } };
const arrow = () => 1, later = async () => { await 0; return "later"; }, asClass = class { static kind = "k" };
const curried = (a: number) => (b: number) => ({ sum: a + b });
const both = (a: number, b: number) => { return a++, a + b; };

function walk(things: unknown[]) {
  let [count, text] = [0, ""], flags = "";
  outer: for (const thing of things) {
    for (const key in thing as object) { if (key === "skip") continue outer; flags += key; }
    switch (typeof thing) { case "number": count += thing; break; case "string": text ||= thing; default: count -= 1 }
    if (!thing) count = -1; else if (count > 90) break; else count++
  }
  do { count-- } while (count > 3 && !(count < 0))
  try { text ?? (() => { throw "never" })(); if (text === "") throw new RangeError("empty") } catch ({ name }: any) { text = name } finally { flags += "!" }
  return [count, text, flags]
}

export async function odd(limit?: number) {
  const list = [2, 10, 1];
  const generator = counting();
  return {
    names: [new Own().name, arrow.name, later.name, asClass.name, curried.name, asClass.kind],
    yields: [generator.next().value, generator.next(21).value, generator.next().value],
    chained: steps.say("a").say("b").said,
    waited: await later(),
    curried: curried(1)(2),
    comma: both(1, 2),
    walked: [walk([1, "b", { a: 1 }, 0]), walk([{ skip: 1, b: 2 }]), walk([100, 5])],
    nothing: (void 0 ?? null) || (none.list && 1) || (0 && 1),
    tagged: ((parts: TemplateStringsArray, ...given: unknown[]) => parts.join("_") + given)`a${1}b`,
    early,
    missing: none.list?.filter((one) => one > 1).toSorted(),
    missingAbove: none.of?.list.filter((one) => one > 1),
    waits: [1, 2, 3].filter((one) => one < (limit ?? 9)).length < (await Promise.resolve(4)),
    ownKind: Shelf.from([1, 2, 3]).filter((one) => one >= 2).length,
    iterator: new Set([1, 2, 3]).values().filter((one) => one > 1).toArray(),
    inPlace: list.sort() === list && list,
    turned: [1, 2].reverse().concat([3, 4].toReversed()),
    spread: Math.max(...[1, 2]) + Math.min(3, ...[4]) + Math.round(2.5,),
    nested: Math.min(9, Math.max(1, Math.floor(3.7))) < Math.ceil(3.2),
    texts: "a" < "b" && "b" >= "a",
    dates: new Date(1) > new Date(0),
    big: 2n > 1n,
    typed: [1, "a"].filter<string>((one): one is string => typeof one === "string"),
    overLines: [3, 4]
      // a comment, with a "quote" and a )
      .filter(
        (one) => one > 3,
      )
      .length,
    noOrder: 5 - 5 || 7,
    inText: `${1 < 2 ? "yes" : "no"}`,
    byAge: people.toSorted((a, b) => b.age - a.age || a.name.length - b.name.length).map(({ name = "?" }) => name).join(),
    never: [1].filter((one) => one < Number.NaN),
  };
}
"""
GAVE = {
    "names": ["own", "arrow", "later", "asClass", "curried", "k"], "yields": [1, 42, 7], "chained": ["a", "b"], "waited": "later", "curried": {"sum": 3}, "comma": 4,
    "walked": [[-2, "b", "0a!"], [-1, "RangeError", "!"], [3, "RangeError", "!"]], "nothing": 0, "tagged": "a_b1",
    "early": [1, 2, 3], "waits": True, "ownKind": 2, "iterator": [2, 3], "inPlace": [1, 10, 2], "turned": [2, 1, 4, 3], "spread": 8, "nested": True,
    "texts": True, "dates": True, "big": True, "typed": ["a"], "overLines": 1, "noOrder": 7, "inText": "yes", "byAge": "?,?,Al,Ben", "never": [],
}


def test_code_gives_the_same_while_it_is_watched(project):
    top = 'import { odd } from "./odd.ts";\nimport { writeFileSync } from "node:fs";\n'
    done = show(project, ("Everything.", "return {", 'odd().then((all) => writeFileSync("gave.json", JSON.stringify(all)))'), code=ODD, top=top, name="odd.ts")
    assert (project / "gave.json").exists(), done.stdout + done.stderr
    assert json.loads((project / "gave.json").read_text()) == GAVE


def test_what_was_sorted_before_the_first_call(project):
    top = 'import { early, odd } from "./odd.ts";\n'
    assert asked(project, ("They stand in order.", "[3, 1, 2].toSorted", "early.join()"), code=ODD, top=top, name="odd.ts") == [
        '- "They stand in order.": `early.join()` does not say what was called. Can the call itself stand there?',
    ]


def test_a_minus_that_orders_nothing(project):
    top = 'import { odd } from "./odd.ts";\n'
    assert asked(project, ("Else it is 7.", "5 - 5 || 7", "odd().then((all) => all.noOrder)"), code=ODD, top=top, name="odd.ts") == []


def test_code_that_runs_in_a_program_of_its_own(project):
    """What happens there cannot be watched, so nothing is said about it."""
    code = GOODS + "\nconsole.log(shipping(Number(process.argv[2])));\n"
    top = 'import { execFileSync } from "node:child_process";\nconst run = (total: number) => execFileSync("node", ["--disable-warning=ExperimentalWarning", "goods.ts", String(total)], { encoding: "utf8" }).trim();\n'
    done = show(project, with_calls(SHIPPING, "run(1200)"), code=code, top=top)
    assert "run(1200) → 0" in done.stdout, done.stdout + done.stderr
    assert "To look at" not in done.stdout and "No call shows" not in done.stdout


def test_no_calls_at_all(project):
    assert asked(project, ORDER[:2], SHIPPING[:2], top="")[0] == '- "The dearest stands first, and what costs the …": no call shows what `b.price - a.price` does.'


@pytest.mark.parametrize("name, code", [
    ("price.mjs", "export const price = (count) => (count > 10 ? 5 : 7) * count;\n"),
    ("price.js", "export const price = (count) => (count > 10 ? 5 : 7) * count;\n"),
    ("price.cjs", "exports.price = (count) => (count > 10 ? 5 : 7) * count;\n"),
])
def test_plain_javascript_is_watched_too(project, name, code):
    top = f'import {{ price }} from "./{name}";\n'
    row = ("More than 10 cost 5 each.", "count > 10", "price(12)")
    assert asked(project, row, code=code, top=top, name=name) == ['- "More than 10 cost 5 each.": no call stands exactly at the limit of `count > 10`.']
    assert asked(project, with_calls(row, "price(10)", "price(11)"), code=code, top=top, name=name) == []
