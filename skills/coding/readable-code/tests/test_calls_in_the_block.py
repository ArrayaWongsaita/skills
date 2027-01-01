"""Every call stands below its sentence, where the reader looks for it."""

import subprocess

from conftest import SKILL

SHOP = """type Order = { goods: number; isMember: boolean };

export function priceOf({ goods, isMember }: Order): number {
  if (goods === 0) return 0;
  const discount = isMember ? Math.floor(goods / 10) : 0;
  const shipping = goods - discount >= 1000 ? 0 : 50;
  return goods - discount + shipping;
}

export function names(orders: { name: string }[]): string {
  return orders
    .map((order) => order.name)
    .toSorted()
    .join(", ");
}

export function run([command, ...words]: string[]): string {
  switch (command) {
    case "add": return `Added ${words.join(" ")}`;
    case "list": return "Nothing yet";
    default: return "What?";
  }
}

const answers: Record<string, (name?: string) => string> = {
  hello: (name = "you") => `Hello ${name}`,
  bye: () => "Bye",
};

export const answer = (word: string, name?: string) => answers[word]?.(name) ?? "Pardon?";
"""


def show(project, rows, code=SHOP):
    (project / "shop.ts").write_text(code)
    (project / "sentences.ts").write_text('import * as shop from "./shop.ts";\nconst { answer, names, priceOf, run } = shop as Record<string, (...given: any[]) => any>;\n' + rows)
    done = subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.ts", "shop.ts"], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert done.returncode == 0, done.stderr
    return done.stdout


def calls(project, rows, code=SHOP):
    block = show(project, rows, code).partition("\n```\n")[0]
    return [call for line in block.splitlines() if line.startswith("      ") and not line.startswith("        |") for call in line.strip().split(" · ")]


def test_every_call_stands_below_its_sentence(project):
    """A script that left out what "showed nothing new" left out the proofs for the hardest sentences: it cannot know what a call is about."""
    out = show(project, """export default [
      ["A member gets 10 percent off, rounded down.", "const discount", () => priceOf({ goods: 1005, isMember: true }), () => priceOf({ goods: 1006, isMember: true })],
      ["Goods for 1000 or more cost no shipping.", "const shipping", () => priceOf({ goods: 1000, isMember: false }), () => priceOf({ goods: 999, isMember: false })],
      ["An order without goods costs nothing.", "goods === 0", () => priceOf({ goods: 0, isMember: false })],
    ];""")
    assert """
A member gets 10 percent off, rounded down.
  :5  const discount = isMember ? Math.floor(goods / 10) : 0;
      priceOf({ goods: 1005, isMember: true }) → 955 · priceOf({ goods: 1006, isMember: true }) → 956

Goods for 1000 or more cost no shipping.
  :6  const shipping = goods - discount >= 1000 ? 0 : 50;
      priceOf({ goods: 1000, isMember: false }) → 1000 · priceOf({ goods: 999, isMember: false }) → 1049

An order without goods costs nothing.
  :4  if (goods === 0) return 0;
      priceOf({ goods: 0, isMember: false }) → 0
""" in out, out


def test_calls_that_follow_each_other_share_the_same_outcome(project):
    rows = """export default [["`run` knows two words.", "default:",
      () => run(["list"]), () => run(["dance"]), () => run(["sing"]), () => run([]), () => run(["list"]), () => names(undefined), () => names(undefined)]];"""
    assert calls(project, rows) == [
        'run(["list"]) → Nothing yet', 'run(["dance"]), run(["sing"]), run([]) → What?', 'run(["list"]) → Nothing yet',
        "names(undefined), names(undefined) → throws Cannot read properties of undefined (reading 'map')",
    ]


def test_a_way_of_several_steps_has_its_own_outcome(project):
    """`names([]); run(["dance"]), run(["sing"]) → What?` would read as one way."""
    rows = """export default [["`run` knows two words.", "default:",
      () => { names([]); return run(["dance"]); }, () => run(["sing"]), () => run(["hop"]), () => [run(["fly"]), run(["swim"])], () => run(["walk"])]];"""
    assert calls(project, rows) == [
        'names([]); run(["dance"]) → What?', 'run(["sing"]), run(["hop"]) → What?', 'run(["fly"]) → What?', 'run(["swim"]) → What?', 'run(["walk"]) → What?',
    ]


def test_many_calls_with_the_same_outcome(project):
    words = ", ".join(f'() => run(["dance", "{word * 9}"])' for word in ["one", "two", "six", "ten"])
    out = show(project, f"""export default [["`run` knows two words.", "default:", {words}]];""")
    assert """
      run(["dance", "oneoneoneoneoneoneoneoneone"]), run(["dance", "twotwotwotwotwotwotwotwotwo"]),
      run(["dance", "sixsixsixsixsixsixsixsixsix"]), run(["dance", "tentententententententenen"]) → What?
""".replace("tentententententententenen", "ten" * 9) in out, out


def test_the_block_names_only_what_the_calls_use(project):
    out = show(project, """const [cy, ann] = ["Cy", "Ann"].map((name) => ({ name }));
const di = { name: "Di" };
export default [["In order.", ".toSorted()", () => names([cy, ann])]];""")
    assert "\n  const [cy, ann] = " in out and "const di" not in out, out


def test_a_sentence_whose_line_says_it_all_stands_directly_above_the_next_one(project):
    """Two sentences about one line stand above it together."""
    out = show(project, """export default [
      ["Shipping costs 50,", "const shipping"],
      ["and nothing from 1000 on.", "const shipping", () => priceOf({ goods: 1000, isMember: false }), () => priceOf({ goods: 999, isMember: false })],
      ["An order without goods costs nothing.", "goods === 0", () => priceOf({ goods: 0, isMember: false })],
      ["`names` gives the names,", ".map("],
      ["in the order of the alphabet.", ".toSorted()"],
    ];""")
    assert """
Shipping costs 50,
and nothing from 1000 on.
  :6  const shipping = goods - discount >= 1000 ? 0 : 50;
      priceOf({ goods: 1000, isMember: false }) → 1000 · priceOf({ goods: 999, isMember: false }) → 1049

An order without goods costs nothing.
  :4  if (goods === 0) return 0;
      priceOf({ goods: 0, isMember: false }) → 0

`names` gives the names,
  :12  .map((order) => order.name)
in the order of the alphabet.
  :13  .toSorted()

""" in out, out


def test_a_call_that_only_says_true(project):
    """The reader wants to see what came out. A yes or no that the code itself gives is an outcome."""
    rows = """const all = "Ann, Cy";
export default [["In order.", ".toSorted()", () => names([{ name: "Cy" }, { name: "Ann" }]) === all]];"""
    question = '- "In order.": `names([{ name: "Cy" }, { name: "Ann" }]) === all` gives only `true`. End it with what came out.'
    assert question in show(project, rows).splitlines()
    assert "End it with what came out" not in show(project, rows.replace(" === all]", ".includes(all)]"))


def test_a_text_of_several_lines_that_a_call_uses(project):
    out = show(project, """const all = `Ann
  Cy`;
export default [["In order.", ".toSorted()", () => names([{ name: all }, { name: "Ann" }])]];""")
    assert "  const all = `Ann ↵   Cy`\n" in out, out


def test_rows_that_the_file_computes(project):
    out = show(project, """const people = [{ name: "Cy" }, { name: "Ann" }];
const calls = [() => names(people.slice(1)), () => names(people)];
export default ["In order."].map((sentence) => [sentence, ".map(", ".toSorted()", ...calls]);""")
    assert "      names(people.slice(1)) → Ann · names(people) → Ann, Cy\n" in out, out
