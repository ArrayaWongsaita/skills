"""What no call gets to has never been tried. The writer is asked about it, and the reader sees the number of its line."""

import subprocess

import pytest
from conftest import SKILL, git

OFFICE = """const bookings: { name: string; isCancelled: boolean }[] = [];

export function book(name: string) {
  if (name === "") refuse("no-name");
  if (bookings.length >= 2) {
    const waiting = bookings.length - 1;
    if (waiting > 5) return "Come back tomorrow";
    return `Full, ${waiting} waiting`;
  }

  bookings.push({ name, isCancelled: false });
  return "Booked";
}

export function cancel(name: string) {
  const booking = bookings.find((one) => one.name === name) ?? refuse("unknown");
  if (booking.isCancelled)
    throw new Error("already-cancelled");
  booking.isCancelled = true;
}

export function open(): string[] {
  return bookings.filter((one) => !one.isCancelled).map((one) => one.name);
}

function refuse(reason: string): never {
  throw new Error(reason);
}

if (process.argv.includes("--list")) {
  console.log(open().join());
}
"""


def show(project, rows, code=OFFICE):
    (project / "office.ts").write_text(code)
    (project / "sentences.ts").write_text(f'import {{ book, cancel, open }} from "./office.ts";\nexport default [\n{rows}\n];\n')
    done = subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.ts", "office.ts"], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert done.returncode == 0, done.stderr
    return done.stdout


def asked(project, rows, code=OFFICE):
    return [line for line in show(project, rows, code).partition("To look at:\n")[2].splitlines() if "no call gets to" in line.lower()]


def test_each_place_that_was_never_tried_is_asked_about_once(project):
    """A function speaks for its lines, the first line of a block for the others in it, and a line for what it would call, here `refuse`.
    What stands outside of the functions runs when the program starts, and no call can get there."""
    assert asked(project, '["`book` takes a name.", "bookings.push", () => book("Ann")],') == [
        '- No call gets to `refuse("no-name");` (:4).',
        "- No call gets to `const waiting = bookings.length - 1;` (:6).",
        "- No call gets to `cancel` (:15).",
        "- No call gets to `open` (:22).",
    ]


def test_the_sentence_that_names_the_line_is_asked_about_it(project):
    """Also when it names a later line of the same block."""
    rows = """
      ["`book` takes a name,", "bookings.push", () => book("Ann"), () => open()],
      ["and nobody without one.", 'refuse("no-name")'],
      ["Who comes after the second one waits.", "`Full, ${waiting} waiting`"],
      ["A booking is cancelled once.", "already-cancelled", () => { cancel("Ann"); return open(); }],
    """
    assert asked(project, rows) == [
        '- "and nobody without one.": no call gets to `refuse("no-name");`.',
        '- "Who comes after the second one waits.": no call gets to `const waiting = bookings.length - 1;`.',
        '- "A booking is cancelled once.": no call gets to `throw new Error("already-cancelled");`.',
        '- No call gets to `refuse("unknown")` (:16).',
    ]


def test_a_line_that_throws_was_reached(project):
    rows = """
      ["`book` takes a name.", "bookings.push", () => book(""), () => book("Ann"), () => open()],
      ["A booking is cancelled once.", "already-cancelled", () => { cancel("Ann"); return cancel("Ann"); }, () => cancel("Dee")],
    """
    assert asked(project, rows) == ["- No call gets to `const waiting = bookings.length - 1;` (:6)."]
    assert asked(project, rows.replace(', () => cancel("Dee")', "")) == ["- No call gets to `const waiting = bookings.length - 1;` (:6).", '- No call gets to `refuse("unknown")` (:16).']


def test_the_reader_sees_their_numbers(project):
    out = show(project, '["`book` takes a name.", "bookings.push", () => book("Ann"), () => open()],')
    assert "\n\nNo call shows what these lines do: :4, :6, :15\n" in out, out


@pytest.mark.parametrize("function, call, line", [
    ("const old = (names: string[]) => names.filter((name) => name.endsWith(\"!\"));", "old([])", 'name.endsWith("!")'),
    ("function old(names: string[]) { for (const name of names) console.log(name); return names.length; }", "old([])", "console.log(name);"),
    ("function old(names: string[]) { try { return names.join(); } catch { return \"\"; } }", "old([])", 'return "";'),
    ("function old(names: string[]) { switch (names.length) { case 0: return 1; case 1: return 2; } }", "old([])", "return 2;"),
    ("function old(names: string[]) { if (names.length > 0) return 1; else return 2; }", "old([])", "return 1;"),
    ("function old(names: string[]) { let n = 0; while (n < names.length) n++; return n; }", "old([])", "n++;"),
    ("class Old { give(names: string[]) { return names.length; } take() { return 1; } }\nconst old = (names: string[]) => new Old().give(names);", "old([])", "take"),
    ("const old = (names: string[]) => names[0] ? first(names) : none();\nconst first = (names: string[]) => names[0];\nconst none = () => \"Nobody\";", "old([])", "first(names)"),
    ("const old = (names: string[]) => names.length > 0 && first(names);\nfunction first(names: string[]) { if (names.length > 5) return 5; return names[0]; }", "old([])", "first(names)"),
    ("const old = (names: string[]) => { const say = { hello: () => \"Hello\", bye: () => \"Bye\" }; return say.hello(); };", "old([])", "bye"),
    ("const old = (names: string[]) => names.map((name) => { const [first] = name; return first; });", "old([])", "(name) => { const [first] = name; return first; }"),
])
def test_places_that_can_stay_untried(project, function, call, line):
    (project / "office.ts").write_text(f"const limit = 12;\n{function}\nexport {{ old }};\n")
    (project / "sentences.ts").write_text(f'import {{ old }} from "./office.ts";\nexport default [["Something.", "const limit", () => {call}]];\n')
    done = subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.ts", "office.ts"], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    questions = [one for one in done.stdout.partition("To look at:\n")[2].splitlines() if "no call gets to" in one.lower()]
    assert [one.split("`")[1::2][-1] for one in questions] == [line], done.stdout + done.stderr


def test_in_old_code_only_the_new_lines_count(project):
    (project / "office.ts").write_text(OFFICE)
    git(project, "init", "-q")
    git(project, "add", "-A")
    git(project, "commit", "-qm", "start")
    code = OFFICE.replace("  booking.isCancelled = true;", '  booking.isCancelled = true;\n  if (bookings.length > 9) return "Long list";')
    assert asked(project, '["`book` takes a name.", "bookings.push", () => book("Ann")],', code) == ['- No call gets to `return "Long list";` (:20).']


def test_without_any_call_nobody_asks_about_each_line(project):
    assert asked(project, '["`book` takes a name.", "bookings.push"],') == []


def test_a_file_is_named_once_in_the_last_lines(project):
    (project / "prices.ts").write_text("export function priceOf(age: number) {\n  if (age > 64) return 3;\n  if (age < 12) return 2;\n  return 5;\n}\n")
    (project / "office.ts").write_text(OFFICE)
    (project / "sentences.ts").write_text('import { book } from "./office.ts";\nimport { priceOf } from "./prices.ts";\nexport default [["A name is taken.", "bookings.push", () => book("Ann"), () => priceOf(30)]];\n')
    done = subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.ts", "office.ts", "prices.ts"], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert "\n\nNo call shows what these lines do: office.ts:4, :6, :15, :22, prices.ts:2, :3\n" in done.stdout, done.stdout + done.stderr
    assert "\n\nNo sentence names what these lines decide: office.ts:4, :5, :7, :16, :17, :30, prices.ts:2, :3\n" in done.stdout, done.stdout
