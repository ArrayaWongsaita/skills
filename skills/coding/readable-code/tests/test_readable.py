"""The checker points at places, and stays silent about code that is fine."""

import pytest

from conftest import git, places, run


GOOD = """
export function borrow(book: Book, loans: Loan[], today: Date): Answer {
  if (book.kind === "reference") return refuse("not-for-lending");

  const openLoans = loans.filter((loan) => !loan.returnedOn);
  if (openLoans.length >= 5) return refuse("too-many-loans");
  if (openLoans.some((loan) => isOverdue(loan, today))) return refuse("has-overdue-loan");

  const days = book.kind === "film" ? 7 : 21;
  return { ok: true, dueOn: addDays(today, days) };
}

export function renew(loan: Loan, today: Date): Answer {
  if (isOverdue(loan, today)) return refuse("overdue");
  return { ok: true, dueOn: addDays(loan.dueOn, 14) };
}

function isOverdue(loan: Loan, today: Date) {
  return today > loan.dueOn;
}

function addDays(date: Date, days: number) {
  return new Date(date.getTime() + days * 86_400_000);
}

function refuse(reason: string): Answer {
  return { ok: false, reason };
}
"""


def test_silent_about_good_code(project):
    assert places(project, GOOD) == []


def test_a_number_that_is_needed_once(project):
    assert places(project, "const MAX_LOANS = 5;\nexport const isFull = (count: number) => count >= MAX_LOANS;\n") == [
        "1: MAX_LOANS = 5: needed once. Can the number stand in its line?"
    ]


def test_a_number_that_two_places_need(project):
    code = "const DAY = 86_400_000;\nexport const next = (time: number) => time + DAY;\nexport const last = (time: number) => time - DAY;\n"
    assert places(project, code) == []


def test_a_number_that_other_files_can_need(project):
    assert places(project, "export const MAX_LOANS = 5;\nexport const isFull = (count: number) => count >= MAX_LOANS;\n") == []


def test_a_helper_of_one_line_that_is_needed_once(project):
    code = "export const canPay = (user: User) => hasCard(user) && user.age >= 18;\nfunction hasCard(user: User) {\n  return user.card !== undefined;\n}\n"
    [place] = places(project, code)
    assert place.startswith("2: hasCard: one line that is needed once.")


def test_a_helper_whose_one_statement_takes_many_lines(project):
    code = "export const start = (name: string) => bookingOf(name);\nfunction bookingOf(name: string) {\n  return {\n    name,\n    isPaid: false,\n    seats: 1,\n  };\n}\n"
    assert places(project, code) == []


@pytest.mark.parametrize("body", ["new Date(day)", "(day.getTime() - 1) / 1000", "Math.round(day * 100) / 100", "day.split(',')", "list.reduce((sum, one) => sum + one, 0)"])
def test_machinery_may_stand_behind_a_name(project, body):
    assert places(project, f"export const use = (day: any, list: number[]) => how(day, list);\nfunction how(day: any, list: number[]) {{\n  return {body};\n}}\n") == []


def test_a_private_method_counts_as_a_helper_and_a_public_one_does_not(project):
    code = "export class Desk {\n  open(user: User) {\n    return this.isKnown(user);\n  }\n  private isKnown(user: User) {\n    return user.id !== '';\n  }\n}\n"
    [place] = places(project, code)
    assert place.startswith("5: isKnown: one line that is needed once.")


def test_a_let_that_changes(project):
    [place] = places(project, "export function fee(paid: number) {\n  let result = 50;\n  if (paid < 50) result = paid;\n  return result;\n}\n")
    assert place.startswith("2: let result:")


def test_a_let_that_only_an_inner_function_changes_is_a_memory(project):
    code = "export function watch(load: () => Promise<string>, show: (text: string) => void) {\n  let isWanted = true;\n  load().then((text) => isWanted && show(text));\n  return () => { isWanted = false; };\n}\n"
    assert places(project, code) == []


def test_a_let_that_a_loop_counts_down_is_fine(project):
    code = "export function take(points: number, batches: number[]) {\n  let left = points;\n  for (const batch of batches) {\n    left -= Math.min(left, batch);\n  }\n  return left;\n}\n"
    assert places(project, code) == []


def test_a_choice_inside_a_calculation(project):
    [place] = places(project, "export const shipping = (goods: number, island: boolean) => (goods >= 1000 ? 0 : 50) + 100;\n")
    assert place.startswith("1: a choice inside a calculation: goods >= 1000 ? 0 : 50.")


def test_two_cases_are_fine_and_three_are_not(project):
    assert places(project, 'export const days = (kind: string) => (kind === "film" ? 7 : 21);\n') == []
    [place] = places(project, 'export const days = (kind: string) => (kind === "film" ? 7 : kind === "game" ? 14 : 21);\n')
    assert place.startswith("1: three or more cases in `? :`")


def test_the_same_condition_twice(project):
    condition = "book.reservedBy !== undefined && book.reservedBy !== readerId"
    code = f"export const canBorrow = (book: Book, readerId: string) => {condition};\nexport const canRenew = (book: Book, readerId: string) => book.isWhole && ({condition});\n"
    [place] = places(project, code)
    assert place.startswith("1: said 2 times, or nearly (lines 1, 2)")


def test_two_filters_that_ask_for_something_else_are_not_the_same(project):
    code = 'export const open = (all: T[]) => all.filter((one) => one.status === "open").length;\nexport const old = (all: T[]) => all.filter((one) => one.openedAt < lastYear).length;\n'
    assert places(project, code) == []


def test_a_short_chain_only_from_the_third_time_on(project):
    line = "export const {name} = ({entries}: Entry[]) => sum({entries}.map((entry) => entry.hours));\n"
    twice = line.format(name="one", entries="ofPerson") + line.format(name="two", entries="ofWeek")
    assert places(project, twice) == []
    [place] = places(project, twice + line.format(name="three", entries="ofProject"))
    assert place.startswith("1: said 3 times, or nearly (lines 1, 2, 3)")


def test_a_list_that_is_grouped_by_another_field_is_no_repeat(project):
    """The two lines say what they group by, and nothing else. In reports this was asked nearly every time, and led to a wrapper around `Map.groupBy`."""
    grouped = "export const people = (entries) => Map.groupBy(entries, (entry) => entry.person);\nexport const projects = (entries) => Map.groupBy(entries, (entry) => entry.project);\n"
    assert places(project, grouped + grouped.replace("people", "days").replace("projects", "weeks").replace("person", "day").replace("project", "week")) == []
    [place] = places(project, grouped.replace("entry.person", "entry.hours > 0 && entry.isPaid").replace("entry.project", "entry.hours > 0 && entry.isPaid"))
    assert "said 2 times" in place


OLDEST = "type Bike = {{ since: number; name: string }};\nexport function oldestOf(bikes: Bike[], limit: number) {{\n  {}\n}}\n"


@pytest.mark.parametrize("body", [
    "let best: Bike | undefined;\n  for (const bike of bikes) {\n    if (!best || bike.since < best.since) best = bike;\n  }\n  return best;",
    "let best = bikes[0];\n  for (let i = 1; i < bikes.length; i++) {\n    if (bikes[i].since < best.since) best = bikes[i];\n  }\n  return best;",
    "let best = 0;\n  for (const { since } of bikes) {\n    if (best < since) {\n      best = since;\n    }\n  }\n  return best;",
    "let best: { bike: Bike; dock: number } | null = null;\n  for (const [dock, bike] of bikes.entries()) {\n    if (bike.since > limit) continue;\n    if (best === null || bike.since < best.bike.since) best = { bike, dock };\n  }\n  return best;",
])
def test_the_smallest_or_the_largest_found_by_hand(project, body):
    [place] = places(project, OLDEST.format(body))
    assert place == "3: let best: the smallest or the largest of a list, found step by step. Can `list.toSorted(…)[0]` or `Math.max(…)` give it at once?"


@pytest.mark.parametrize("body", [
    "let place = 0;\n  for (const [index, bike] of bikes.entries()) {\n    if (index === 0 || bike.since !== bikes[index - 1].since) place = index + 1;\n  }\n  return place;",
    "let from = 0;\n  for (const bike of bikes) {\n    if (from < limit) from = after(bike);\n  }\n  return from;\n  function after(bike: Bike) { return bike.since; }",
    "let left = limit;\n  for (const bike of bikes) {\n    if (bike.since < left) left -= bike.since;\n  }\n  return left;",
])
def test_what_a_loop_keeps_but_does_not_compare_for(project, body):
    assert places(project, OLDEST.format(body)) == []


@pytest.mark.parametrize("condition", ["!(await stock.reserve(lines))", "!(isOpen && isFree)"])
def test_a_whole_expression_turned_round(project, condition):
    code = f"export async function order(lines: Line[], stock: Stock, isOpen: boolean, isFree: boolean) {{\n  if ({condition}) return refuse();\n}}\n"
    [place] = places(project, code)
    assert place.startswith("2: not of a whole expression")


def test_a_comparison_turned_round_also_refuses_what_is_no_number(project):
    assert places(project, "export const isWrong = (hours: number) => !(hours > 0);\n") == []


def test_time_that_is_counted_inside_a_condition(project):
    count = "now.getTime() - ticket.closedAt.getTime() {0} 14 * 24 * 60 * 60 * 1000"
    [place] = places(project, f"export function reopen(ticket: Ticket, now: Date) {{\n  if ({count.format('>')}) return refuse();\n}}\n")
    assert place.startswith("2: counts time inside a condition")
    assert places(project, f"export const closedLongAgo = (ticket: Ticket, now: Date) => {count.format('>')};\n") == []


@pytest.mark.parametrize("code, has", [
    ("export const answer = (body: Body) => new Response(JSON.stringify(body), { status: 200, headers });", "Response.json"),
    ("export const inOrder = (list: number[]) => [...list].sort((a, b) => a - b);", "toSorted"),
])
def test_what_the_platform_has_already(project, code, has):
    [place] = places(project, code + "\n")
    assert place.startswith("1: the platform has this:") and has in place


def test_a_long_function_but_not_a_story_of_forty_lines_or_a_long_page(project):
    of = lambda count: "export function run(steps: number[]) {\n" + "".join(f"  steps.push({n});\n" for n in range(count - 2)) + "}\n"
    assert places(project, of(40)) == []
    [place] = places(project, of(41))
    assert place.startswith("1: run: 41 lines.")

    items = "\n".join(f"      <li>{n}</li>" for n in range(40))
    assert places(project, f"export function List() {{\n  return (\n    <ul>\n{items}\n    </ul>\n  );\n}}\n", "list.tsx") == []


@pytest.mark.parametrize("inner", ["async function step{n}() {{", "const step{n} = () => {{", "const all{n} = {{ async step() {{", "const all{n} = {{ step: () => {{"])
def test_a_function_that_only_holds_others_is_not_long(project, inner):
    lines = "\n".join(f"    steps.push({n});" for n in range(12))
    closing = "  } };" if "{{ " in inner else "  }"
    steps = "\n\n".join(f"  {inner.format(n=n)}\n{lines}\n{closing}" for n in range(4))
    assert places(project, f"export function open(steps: number[]) {{\n{steps}\n}}\n") == []


def test_a_long_function_inside_another(project):
    lines = "\n".join(f"      steps.push({n});" for n in range(45))
    [place] = places(project, f"export function open(steps: number[]) {{\n  return {{\n    async run() {{\n{lines}\n    }},\n  }};\n}}\n")
    assert place.startswith("3: run: 47 lines.")


def test_many_comments_but_not_those_for_tools(project):
    tool = "// eslint-disable-next-line no-console\nconsole.log(1);\n"
    comments = [f"{start}adds {n}{end}\nexport const plus{n} = (n: number) => n + {n};\n" for n, (start, end) in enumerate([("// ", ""), ("/** ", " */"), ("// ", "")], 1)]
    assert places(project, "// one comment\n// of three\n// lines\n" + tool + comments[1]) == []
    [place] = places(project, tool + "".join(comments))
    assert place.startswith("3, 5, 7: 3 comments: do they give reasons")


@pytest.mark.parametrize("way", ["export {{ {0} }};", "export default {0};", "module.exports = {{ {0} }};", "exports.isFull = {0};"])
def test_what_is_given_out_at_the_end_of_the_file(project, way):
    code = "const isFull = (count) => count >= 5;\n" + way.format("isFull") + "\n"
    assert places(project, code, "code.js") == []


def test_an_element_of_one_line_is_no_helper(project):
    code = "const Line = (props: Props) => <hr className={props.look} />;\nexport const Page = () => <main><Line look=\"thin\" /></main>;\n"
    assert places(project, code, "page.tsx") == []


NEEDED_ONCE = "const MAX_LOANS = 5;\nexport const isFull = (count: number) => count >= MAX_LOANS;\n"


def committed(project, *names):
    git(project, "init", "-q")
    for name in names:
        (project / name).parent.mkdir(parents=True, exist_ok=True)
        (project / name).write_text("export {};\n")
    git(project, "add", "-A"); git(project, "commit", "-qm", "start")
    for name in names: (project / name).write_text(NEEDED_ONCE)
    return run(project).stdout


@pytest.mark.parametrize("name", ["src/late fees.ts", "src/ค่าปรับ.ts", "src/loans.mts"])
def test_finds_a_changed_file_by_any_name(project, name):
    assert name in committed(project, name)


def test_finds_it_whatever_git_calls_the_two_sides(project):
    (project / "a.ts").write_text("export {};\n")
    git(project, "init", "-q"); git(project, "config", "diff.noprefix", "true"); git(project, "config", "diff.mnemonicPrefix", "true")
    assert "loans.ts" in committed(project, "loans.ts")


def test_leaves_tests_and_declarations_out_unless_they_are_named(project):
    assert committed(project, "loans.test.ts", "loans.spec.tsx", "loans.d.ts") == "nothing to ask about\n"
    assert "MAX_LOANS" in run(project, "loans.test.ts").stdout


def test_leaves_the_core_of_an_architecture_project_to_its_own_checks(project):
    names = ["src/modules/lending/domain/loan.rule.ts", "src/modules/lending/application/borrow.use-case.ts"]
    assert "loan.rule.ts" in committed(project, *names)
    (project / "docs/architecture").mkdir(parents=True)
    (project / "docs/architecture/contract.md").write_text("Contract version: 2.1.0\n")
    assert run(project).stdout == "nothing to ask about\n"


def test_new_code_that_says_again_what_the_old_code_says(project):
    old = 'export function open(tickets: T[]) {\n  return tickets.filter((ticket) => ticket.status !== "closed").length < 10;\n}\n'
    (project / "desk.ts").write_text(old)
    git(project, "init", "-q"); git(project, "add", "-A"); git(project, "commit", "-qm", "start")
    (project / "desk.ts").write_text(old + old.replace("open", "reopen"))
    assert "  5: said 2 times, or nearly (lines 2, 5)" in run(project).stdout


def test_says_what_is_missing(project, tmp_path):
    assert "name the files" in run(project).stderr
    (project / "node_modules/typescript").unlink()
    (project / "code.ts").write_text("export {};\n")
    done = run(project, "code.ts")
    assert done.returncode == 2 and "typescript is not installed" in done.stderr


def test_a_failure_that_the_catch_does_not_see(project):
    code = """
export const book = async (id: string) => fetch(`/bookings/${id}`);
function refuse(status: number) { return new Response(null, { status }); }
export async function handle(id: string) {
  try {
    if (id === "") return refuse(404);
    return book(id);
  } catch {
    return refuse(500);
  }
}
"""
    [place] = places(project, code)
    assert place.startswith("7: book(id) is returned without await")
    assert places(project, code.replace("return book(id)", "return await book(id)")) == []
    without_catch = code.replace("} catch {\n    return refuse(500);\n  }", "} finally {\n    console.log(refuse(500));\n  }")
    assert "finally" in without_catch and places(project, without_catch) == []


def test_a_condition_and_its_opposite_are_no_repeat(project):
    code = """export function bikesHere(jobs: { step: string }[]) {
  return jobs.filter((job) => job.step !== "Picked up").length;
}
export function bikesGone(jobs: { step: string }[]) {
  return jobs.filter((job) => job.step === "Picked up").length;
}
"""
    assert places(project, code) == []
    [place] = places(project, code.replace("!==", "==="))
    assert "said 2 times" in place
