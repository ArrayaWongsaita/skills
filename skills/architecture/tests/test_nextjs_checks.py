"""What `pnpm check` finds in a project with arch-nextjs, and the list of its components.

All faults of one tool are planted in one copy of the example, each in a file of its own, so each tool runs once.
"""

import json
import re
from pathlib import Path

import pytest

from test_nextjs import EXAMPLE, make_lending_desk, make_project
from test_prisma import run, write

LOANS = "src/features/loans"
BLOCKS = "src/shared/blocks"


def odd(shown, imports=""):
    return f"{imports}export function Odd() {{\n  return {shown};\n}}\n"


PRICE_LIST = "\n".join(f'      <li key={{{n}}} className="row-{n}">{{names[{n}]}} costs {{prices[{n}]}} baht</li>' for n in range(8))
PRICES = "export function {}({{ names, prices }}: {{ names: string[]; prices: number[] }}) {{\n  return (\n    <ul className=\"{}\">\n" + PRICE_LIST.replace("{", "{{").replace("}", "}}") + "\n    </ul>\n  );\n}}\n"

DAYS = "export function {}({{ day, count }}: {{ day: string; count: number }}) {{\n  return (\n    <>\n" + "\n".join(f"      <p>{{{{day}}}} is day {n} of {{{{count + {n}}}}}</p>" for n in range(8)) + "\n    </>\n  );\n}}\n"

# Pages are lists of sections, so two of them look alike: that is how they are meant.
TWO_SECTIONS = """import {{ Suspense }} from "react";
import {{ Days }} from "#features/loans/days";
import {{ MyLoans }} from "#features/loans/my-loans";
import {{ PageHeader }} from "#shared/blocks/page-header";
import {{ TableSkeleton }} from "#shared/blocks/table-skeleton";

export default function {name}({{ params }}: PageProps<"/{folder}/[{of}Id]">) {{
  return (
    <Suspense fallback={{<TableSkeleton rows={{2}} />}}>
      {{params.then(({{ {of}Id }}) => (
        <>
          <PageHeader title={{{of}Id}} />
          <Suspense fallback={{<TableSkeleton rows={{2}} />}}>
            <{first} />
          </Suspense>
          <Suspense fallback={{<TableSkeleton />}}>
            <{second} />
          </Suspense>
        </>
      ))}}
    </Suspense>
  );
}}
"""

# What is not wrong: file -> code. No tool says anything about these, or about a file of the example.
ALLOWED = {
    "src/proxy.ts": 'import { NextResponse } from "next/server";\n\nexport const proxy = () => NextResponse.next();\n',
    "src/instrumentation.ts": "export function register() {}\n",
    "src/instrumentation-client.ts": "export {};\n",
    "src/mdx-components.tsx": "export function useMDXComponents() {\n  return {};\n}\n",
    f"{LOANS}/days-alike.tsx": DAYS.format("DaysOnLoan") + "\n// Why not DaysOnLoan: what is said about a repair will change, and a loan stays as it is.\n" + DAYS.format("DaysInRepair"),
    f"{LOANS}/days-counted.tsx": 'import { DaysInRepair, DaysOnLoan } from "./days-alike";\n\nexport const DAYS_COUNTED = [DaysInRepair, DaysOnLoan];\n',
    f"{LOANS}/days.queries.ts": 'import "server-only";\nimport { loansModule } from "#hosts/nextjs-lending.host";\n\n// Why nobody is asked: everybody may know how many there are.\nexport const askForDays = () => loansModule();\n\n/** Anyone may see the nights. */\nexport const askForNights = () => loansModule();\n\n/** The weeks, which everyone sees. */\nexport const askForWeeks = () => loansModule();\n',
    f"{LOANS}/loans-chart.tsx": '"use client";\n\nexport function LoansChart() {\n  return <p>chart</p>;\n}\n',
    f"{LOANS}/loans-chart-later.tsx": 'import dynamic from "next/dynamic";\n\nexport const LoansChart = dynamic(() => import("./loans-chart").then((file) => file.LoansChart));\n',
    f"{BLOCKS}/density.tsx": '"use client";\n\nimport { createContext } from "react";\n\nexport const Density = createContext("wide");\n',
    f"{LOANS}/use-days.ts": '"use client";\n\nimport { useState } from "react";\n\nexport function useDays() {\n  return useState(1);\n}\n',
    f"{LOANS}/days.tsx": 'import { useDays } from "./use-days";\n\nexport function Days() {\n  const [days] = useDays();\n  return <p>{days}</p>;\n}\n',
    f"{LOANS}/days.spec.tsx": 'import { expect, it } from "vitest";\nimport { Days } from "./days";\n\nit("has days", () => expect([<button key="1">Go</button>, Days]).toHaveLength(2));\n',
    f"{LOANS}/days.actions.ts": '"use server";\n\nimport { openAction } from "#shared/form/action";\nimport { giveBackSchema } from "./loans.schema";\n\nexport type Days = number;\nexport const countDays = openAction(giveBackSchema, async () => undefined);\n',
    "src/app/api/days/route.ts": 'export { GET } from "../more/route";\n',
    "src/app/api/more/route.ts": 'import { loansModule } from "#hosts/nextjs-lending.host";\n\nexport const GET = () => Response.json(Object.keys(loansModule()));\n',
    "src/app/days/page.tsx": 'import { Days } from "#features/loans/days";\nimport { PageHeader } from "#shared/blocks/page-header";\n\nexport default function DaysPage() {\n  return (\n    <>\n      <PageHeader title="Days" />\n      <Days />\n    </>\n  );\n}\n',
    "src/app/people/[personId]/page.tsx": TWO_SECTIONS.format(name="PersonPage", folder="people", of="person", first="Days", second="MyLoans"),
    "src/app/teams/[teamId]/page.tsx": TWO_SECTIONS.format(name="TeamPage", folder="teams", of="team", first="MyLoans", second="Days"),
}


def plant(tmp_path_factory, name, faults):
    root = make_lending_desk(tmp_path_factory.mktemp(name) / "project", install=False)
    write(root, {file: code for file, code, _ in faults.values()} | ALLOWED)
    return root


# --- How components are made and used: fault -> file, code, message

PARTS = {
    "<button> by hand": (f"{LOANS}/odd-button.tsx", odd("<button>Go</button>"), "2: <button> by hand. Use Button of #shared/ui/button"),
    "<h1> by hand in a page": ("src/app/odd/page.tsx", "export default function OddPage() {\n  return <h1>Odd</h1>;\n}\n", "2: <h1> by hand. Use PageHeader of #shared/blocks/page-header"),
    "a page that hands on the address": (
        "src/app/odd-address/[loanId]/page.tsx",
        'import { MyLoans } from "#features/loans/my-loans";\n\nexport default function OddAddressPage({ params }: { params: Promise<{ loanId: string }> }) {\n  return <MyLoans params={params} />;\n}\n',
        "4: only a page reads the address. Hand on what stands in it: {params.then(({ loanId }) => <MyLoans loanId={loanId} />)}",
    ),
    "a page that hands on the words of a search": (
        "src/app/odd-search/page.tsx",
        'import { MyLoans } from "#features/loans/my-loans";\n\nexport default function OddSearchPage({ searchParams: asked }: { searchParams: Promise<object> }) {\n  return <MyLoans searchParams={asked} />;\n}\n',
        "4: only a page reads the address. Hand on what stands in it",
    ),
    "useForm instead of useActionForm": (
        f"{LOANS}/odd-form.tsx",
        'import { useForm } from "react-hook-form";\nexport function Odd() {\n  const form = useForm();\n  return <p>{form.formState.isDirty}</p>;\n}\n',
        "3: use useActionForm of #shared/form/use-action-form",
    ),
    "<dialog> by hand": (f"{LOANS}/odd-dialog-tag.tsx", odd("<dialog />"), "2: <dialog> by hand. Use FormDialog or ConfirmDialog of #shared/blocks"),
    "a button that Enter presses": (f"{LOANS}/odd-press.tsx", odd("<Button onClick={() => undefined}>Go</Button>", 'import { Button } from "#shared/ui/button";\n'), '3: write <Button type="button" …>. Without it, Enter in a form presses this button'),
    "a button in a shared part that Enter presses": (f"{BLOCKS}/odd-press.tsx", "/** Odd. */\n" + odd("<Button onClick={() => undefined}>Go</Button>").replace("export", 'import { Button } from "#shared/ui/button";\nexport', 1), '4: write <Button type="button" …>'),
    "a dialog put together in a feature": (f"{LOANS}/odd-dialog.tsx", odd("<Dialog />", 'import { Dialog } from "#shared/ui/dialog";\n'), "1: use FormDialog or ConfirmDialog of #shared/blocks"),
    "an action without the frame": (f"{LOANS}/odd.actions.ts", '"use server";\nexport async function odd(loanId: string) {\n  return loanId;\n}\n', "2: make it with signedInAction(schema, …) of the host"),
    "an action without the frame beside a page": ("src/app/odd/odd.actions.ts", '"use server";\nexport const odd = async (loanId: string) => loanId;\n', "2: make it with signedInAction(schema, …) of the host"),
    "an action as the default export": (f"{LOANS}/odd-default.actions.ts", '"use server";\nasync function odd(loanId: string) {\n  return loanId;\n}\nexport default odd;\n', "5: make it with signedInAction(schema, …) of the host"),
    "an action in a shared file": ("src/shared/blocks/odd-action.ts", '"use server";\nexport const odd = async (loanId: string) => loanId;\n', "1: an action stands in the <subject>.actions.ts of its feature"),
    "an action in a host": ("src/hosts/nextjs-odd.host.ts", '"use server";\nexport const odd = async (loanId: string) => loanId;\n', "1: an action stands in the <subject>.actions.ts of its feature"),
    "an action exported below": (f"{LOANS}/odd-below.actions.ts", '"use server";\nasync function odd(loanId: string) {\n  return loanId;\n}\nexport { odd };\n', "5: export it where it is written, and import it from there"),
    "a second address for a component": (f"{LOANS}/index.ts", 'export * from "./my-loans";\n', "1: export it where it is written, and import it from there"),
    "an action inside a component": (
        f"{LOANS}/odd-inline.tsx",
        'export function Odd() {\n  async function wipe() {\n    "use server";\n  }\n  return <p title={wipe.name}>odd</p>;\n}\n',
        "3: an action stands in the <subject>.actions.ts of its feature",
    ),
    "a component that asks a module": (
        f"{LOANS}/odd-asks.tsx",
        'import { loansModule, signedInPersonId, type LoanView } from "#hosts/nextjs-lending.host";\nexport async function OddAsks() {\n  const loans: readonly LoanView[] = await loansModule().listLoans({ borrowerId: (await signedInPersonId()) ?? "" });\n  return <p>{loans.length}</p>;\n}\n',
        "1: ask loansModule in a <subject>.queries.ts or <subject>.actions.ts",
    ),
    "a component that asks who is signed in under another name": (
        f"{LOANS}/odd-who.tsx",
        'import { currentPersonId } from "#hosts/nextjs-lending.host";\nexport async function OddWho() {\n  return <p>{await currentPersonId()}</p>;\n}\n',
        "1: ask currentPersonId in a <subject>.queries.ts or <subject>.actions.ts, which have to ask who is signed in. Only what says who that is may be asked here, and its name begins with `signedIn`",
    ),
    "a page that asks a module": (
        "src/app/odd-asks/page.tsx",
        'import * as host from "../../hosts/nextjs-lending.host";\nexport default function OddPage() {\n  return <p>{Object.keys(host.loansModule()).length}</p>;\n}\n',
        "1: ask host in a <subject>.queries.ts or <subject>.actions.ts",
    ),
    "a query that does not ask who looks": (
        f"{LOANS}/odd.queries.ts",
        'import { loansModule } from "#hosts/nextjs-lending.host";\nexport const findAll = () => loansModule();\n',
        "2: findAll: ask who is signed in, or say above it why everybody may see this",
    ),
    "a second component with the same text": (f"{LOANS}/odd-twice.tsx", PRICES.format("OddPrices", "gap-2") + PRICES.format("OddCosts", "gap-4"), f"the same as OddPrices in {LOANS}/odd-twice.tsx. Make one of them, with props or `children` for what differs. When they change for different reasons, say why above OddCosts, with the name OddPrices"),
    "a page with the text of a component": ("src/app/odd-prices/page.tsx", "export default " + PRICES.format("OddPricesPage", "gap-2").removeprefix("export "), f"the same as OddPrices in {LOANS}/odd-twice.tsx. Make one of them"),
    "a shared part without a line": (f"{BLOCKS}/odd.tsx", odd("<p>odd</p>"), " say in a comment /** … */ above Odd when to use it: `pnpm parts` shows it"),
    "a component that nobody uses": (f"{LOANS}/odd-lonely.tsx", odd("<p>odd</p>"), " no other file uses Odd: delete it, or take the word `export` away when its own file uses it"),
    "a component as an arrow function": (f"{LOANS}/odd-arrow.tsx", "export const OddArrow = () => <p>odd</p>;\n", "1: write it as `function OddArrow(…)`"),
    "a small one that stays in its file": (f"{LOANS}/odd-inner.tsx", "const Small = () => <p>odd</p>;\nexport function OddInner() {\n  return <Small />;\n}\n", "1: write it as `function Small(…)`"),
    "a component in memo": (f"{LOANS}/odd-memo.tsx", 'import { memo } from "react";\nexport const OddMemo = memo(function Odd() {\n  return <p>odd</p>;\n});\n', "2: write it as `function OddMemo(…)`"),
    "a component in React.forwardRef": (f"{BLOCKS}/odd-ref.tsx", 'import * as React from "react";\nexport const OddRef = React.forwardRef(() => <p>odd</p>);\n', "2: write it as `function OddRef(…)`"),
    "a component as the default export": (f"{LOANS}/odd-default.tsx", "export default function OddDefault() {\n  return <p>odd</p>;\n}\n", "1: export it by its name: `export function OddDefault(…)`"),
    "a default export below the component": (f"{BLOCKS}/odd-below.tsx", "function OddBelow() {\n  return <p>odd</p>;\n}\nexport default OddBelow;\n", "4: export it by its name: `export function OddBelow(…)`"),
}


@pytest.fixture(scope="session")
def parts(tmp_path_factory):
    code, out = run(plant(tmp_path_factory, "parts", PARTS), "node", "scripts/check-parts.mjs")
    assert code == 1, out
    return out.splitlines()


@pytest.mark.parametrize("fault", PARTS)
def test_a_component_that_is_made_or_used_wrongly_is_reported(parts, fault):
    file, _, message = PARTS[fault]
    assert [line for line in parts if line.startswith(f"{file}:") and message in line], parts


def test_no_other_component_is_reported(parts):
    planted = {file for file, _, _ in PARTS.values()}
    assert [line for line in parts if line.split(":")[0] not in planted] == []


# --- Who imports whom: fault -> file, code, rule

IMPORTS = {
    "a feature imports another one": (f"{LOANS}/odd-neighbour.tsx", 'import { EquipmentStatus } from "#features/equipment/equipment-status";\nexport const status = EquipmentStatus;\n', "nextjs-features-stay-apart"),
    "a feature imports a page": (f"{LOANS}/odd-page.tsx", 'import Page from "../../app/loans/page";\nexport const page = Page;\n', "nextjs-features-does-not-look-up"),
    "a block knows a feature": (f"{BLOCKS}/odd-feature.tsx", 'import { LoanStatus } from "#features/loans/loan-status";\nexport const status = LoanStatus;\n', "nextjs-blocks-does-not-look-up"),
    "a block knows the host": (f"{BLOCKS}/odd-host.tsx", 'import { loansModule } from "#hosts/nextjs-lending.host";\nexport const loans = loansModule;\n', "modules-and-shared-know-no-host"),
    "a block knows a module": (f"{BLOCKS}/odd-module.tsx", 'import type { LoanView } from "#modules/loans/loans.public-api";\nexport type Loan = LoanView;\n', "shared-knows-no-module"),
    "a field knows a block": ("src/shared/form/odd-field.tsx", 'import { Notice } from "#shared/blocks/notice";\nexport const notice = Notice;\n', "nextjs-form-does-not-look-up"),
    "a ui part knows a block": ("src/shared/ui/odd.tsx", 'import { Notice } from "#shared/blocks/notice";\nexport const notice = Notice;\n', "nextjs-ui-does-not-look-up"),
}


@pytest.fixture(scope="session")
def imports(tmp_path_factory):
    root = plant(tmp_path_factory, "imports", IMPORTS)
    code, out = run(root, "pnpm", "exec", "next", "typegen")
    assert code == 0, out
    _, out = run(root, "node_modules/.bin/depcruise", "src", "--config", ".dependency-cruiser.cjs", "--output-type", "json")
    broken = {}
    for violation in json.loads(out)["summary"]["violations"]:
        broken.setdefault(violation["from"], set()).add(violation["rule"]["name"])
    return broken


@pytest.mark.parametrize("fault", IMPORTS)
def test_an_import_against_the_order_breaks_the_right_rule(imports, fault):
    file, _, rule = IMPORTS[fault]
    assert rule in imports.get(file, set()), imports


def test_no_other_import_breaks_a_rule(imports):
    planted = {file for file, _, _ in IMPORTS.values()}
    assert {file: rules for file, rules in imports.items() if file not in planted} == {}


# --- What React and TypeScript know: fault -> file, code, rule

LINT = {
    "a hook in a condition": (f"{LOANS}/odd-hook.tsx", 'import { useState } from "react";\nexport function Odd({ on }: { on: boolean }) {\n  if (on) useState(0);\n  return <p>odd</p>;\n}\n', "react-hooks/rules-of-hooks"),
    "a hook in a condition of another hook": (f"{BLOCKS}/use-odd.ts", 'import { useState } from "react";\nexport function useOdd(on: boolean) {\n  if (on) useState(0);\n}\n', "react-hooks/rules-of-hooks"),
    "a ref read while drawing": (f"{LOANS}/odd-ref.tsx", 'import { useRef } from "react";\nexport function Odd() {\n  const seen = useRef(0);\n  return <p>{seen.current}</p>;\n}\n', "react-hooks/refs"),
    "a promise that nobody waits for": (
        f"{LOANS}/odd-promise.tsx",
        "async function send() {\n  await Promise.resolve();\n}\nexport function Odd() {\n  const go = () => {\n    send();\n  };\n  return <p onClick={go}>odd</p>;\n}\n",
        "@typescript-eslint/no-floating-promises",
    ),
    "an action that does not wait for the module": (
        f"{LOANS}/odd.actions.ts",
        '"use server";\nimport { loansModule, signedInAction } from "#hosts/nextjs-lending.host";\nimport { giveBackSchema } from "./loans.schema";\n'
        "export const odd = signedInAction(giveBackSchema, async (asked, borrowerId) => {\n  loansModule().giveBackLoan({ ...asked, borrowerId });\n});\n",
        "@typescript-eslint/no-floating-promises",
    ),
}


@pytest.fixture(scope="session")
def lint(tmp_path_factory):
    root = plant(tmp_path_factory, "lint", LINT)
    _, out = run(root, "node_modules/.bin/eslint", "src", "--format", "json")
    return {Path(file["filePath"]).resolve().relative_to(root.resolve()).as_posix(): {one["ruleId"] for one in file["messages"]} for file in json.loads(out)}


@pytest.mark.parametrize("fault", LINT)
def test_a_fault_that_react_or_typescript_knows_is_reported(lint, fault):
    file, _, rule = LINT[fault]
    assert rule in lint[file], lint


def test_no_other_file_gets_a_message(lint):
    planted = {file for file, _, _ in LINT.values()}
    assert {file: rules for file, rules in lint.items() if rules and file not in planted} == {}


# --- File names


def test_only_a_file_with_a_wrong_name_is_reported(tmp_path_factory):
    wrong = f"{LOANS}/OddCard.tsx"
    code, out = run(plant(tmp_path_factory, "names", {"capitals": (wrong, odd("<p>odd</p>"), "")}), "node", "scripts/check-file-names.mjs")
    assert (code, out.splitlines()) == (1, [f"{wrong}: code files in src/features/ are named [a-z0-9-]+, queries, actions, schema, labels"])


# --- The list


@pytest.fixture(scope="session")
def example(tmp_path_factory):
    return make_lending_desk(tmp_path_factory.mktemp("list") / "project", install=False)


def test_the_list_shows_what_a_part_takes_and_when_to_use_it(example):
    code, out = run(example, "node", "scripts/parts.mjs")
    assert code == 0, out
    lines = out.splitlines()
    assert "  ConfirmDialog { trigger, title, children, confirmLabel, confirmAction }  Asks once more before something that cannot be taken back." in lines
    assert "  TextAreaField { ...field }  Several lines of text." in lines
    assert "  useActionForm(schema, { startValues, action, onSaved })  Checks with the schema in the browser, sends to a Server Action, and shows at the fields what the action refused." in lines
    assert "  MyLoans" in lines
    beside_a_page = lines[lines.index("src/app/") + 1 :]
    assert beside_a_page[0] == "  WhoIsHere", "what stands beside a page is found too, and the pages themselves are not parts"
    assert not re.search(r"^  \w+(Page|Layout)\b", out, re.MULTILINE)
    assert "  " + ", ".join(sorted(path.stem for path in (EXAMPLE / "src/shared/ui").iterdir())) in lines


def test_the_list_can_be_searched(example):
    found = run(example, "node", "scripts/parts.mjs", "dialog")[1]
    assert re.findall(r"^  (\w+)", found, re.MULTILINE) == ["ActionButton", "ConfirmDialog", "FormDialog"]
    assert run(example, "node", "scripts/parts.mjs", "nothing-like-this") == (0, "nothing found: `pnpm parts` shows all\n")


def test_an_old_project_is_told_only_about_what_changed(tmp_path):
    """The project is a folder of a larger repository, as in a monorepo."""
    root = make_project(tmp_path / "repository/web", install=False)
    old, changed, new = (f"{LOANS}/{name}.tsx" for name in ("old", "changed", "new"))
    there, again = f"{BLOCKS}/prices.tsx", f"{LOANS}/again.tsx"
    write(root, {old: odd("<button>Go</button>"), changed: odd("<p>odd</p>"), there: "/** Prices. */\n" + PRICES.format("Prices", "gap-2")})
    for command in (["init", "--quiet"], ["add", "."], ["-c", "user.name=a", "-c", "user.email=a@example.com", "commit", "--quiet", "--message", "old"]):
        assert run(root.parent, "git", *command)[0] == 0
    write(root, {changed: odd("<h1>Odd</h1>"), new: odd("<table />"), again: PRICES.format("Again", "gap-2")})

    def said(*options):
        code, out = run(root, "node", "scripts/check-parts.mjs", *options)
        assert code == 1, out
        return {file: [line for line in out.splitlines() if line.startswith(f"{file}:")] for file in {line.split(":")[0] for line in out.splitlines()}}

    assert set(said("--since", "HEAD")) == {changed, new, again}
    assert set(said()) == {old, changed, new, again}
    assert f"the same as Prices in {there}. Make one of them" in " ".join(said("--since", "HEAD")[again])
