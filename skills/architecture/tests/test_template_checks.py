"""The template's checkers, run on the sample project: it passes, and each planted fault is reported for the right reason.

All faults of one tool are planted in one copy of the project, so each tool runs once.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import scaffold
from conftest import ARCH_DIR

TEMPLATE = ARCH_DIR / "arch-core" / "template"
SAMPLE = Path(__file__).parent / "sample"
ORDERING = "src/modules/ordering"


def link_packages(root):
    if shutil.which("pnpm") is None or not (TEMPLATE / "node_modules").is_dir():
        pytest.fail("run pnpm --dir skills/architecture/arch-core/template install --frozen-lockfile first")
    (root / "node_modules").symlink_to(TEMPLATE / "node_modules")


def make_project(root, files=None):
    """The template with the sample project in it, and `files` written over both."""
    shutil.copytree(TEMPLATE, root, ignore=shutil.ignore_patterns("node_modules"))
    shutil.copytree(SAMPLE, root, dirs_exist_ok=True)
    link_packages(root)
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


def make_empty_project(root):
    """What a user has right after scaffold.py."""
    root.mkdir()
    scaffold.scaffold(root, skip_install=True)
    link_packages(root)
    return root


def run(root, *command):
    done = subprocess.run(command, cwd=root, capture_output=True, text=True)
    return done.returncode, done.stdout, done.stderr


# --- File names: file -> part of the message

NAMES = {
    f"{ORDERING}/domain/refund.ts": "end the name with .entity.ts or .value.ts or .rule.ts or .events.ts or .examples.ts",
    f"{ORDERING}/application/order.examples.ts": "end the name with .use-case.ts",
    f"{ORDERING}/domain/price.adapter.ts": "end the name with .entity.ts",
    f"{ORDERING}/domain/order.entity.tsx": "end the name with .entity.ts",
    f"{ORDERING}/domain/discount.rule.ts": "write its tests beside it, in discount.rule.spec.ts",
    f"{ORDERING}/application/notes.md": "end the name with .use-case.ts",
    f"{ORDERING}/domain/rules/refund.rule.ts": "no file belongs in this folder",
    f"{ORDERING}/composition/ordering.composition.ts": "no file belongs in this folder",
    "src/main.ts": "no file belongs in this folder",
    f"{ORDERING}/infrastructure/mongo/orders.adapter.ts": "no file belongs in this folder",
    f"{ORDERING}/presentation/fastify/ordering.routes.ts": "no file belongs in this folder",
    "src/entry/deep.ts": "no file belongs in this folder",
    f"{ORDERING}/admin.public-api.ts": "only ordering.public-api.ts belongs in this folder",
    f"{ORDERING}/presentation/web/helpers.ts": "end the name with .routes.ts or .page.ts",
    f"{ORDERING}/presentation/http/ordering.client.ts": "end the name with .http.ts",
    "src/pages/orders/order-list.tsx": "code files in src/pages/ are named page, layout",
    "src/features/orders/OrderLine.ts": "code files in src/features/ are named [a-z-]+",
    "src/shared/helpers.ts": "end the name with .value.ts",
    "src/shared/fastify-responses.ts": "end the name with .value.ts",
}
LEFT_ALONE = [
    f"{ORDERING}/application/finish-order.step.ts",
    "src/.DS_Store",
    f"{ORDERING}/.DS_Store",
    "src/modules/.cache/a.json",
    f"{ORDERING}/domain/__snapshots__/order.entity.spec.ts.snap",
    "src/shared/clock.ports.ts",
    f"{ORDERING}/infrastructure/external/payments.adapter.ts",
]


@pytest.fixture(scope="session")
def misplaced(tmp_path_factory):
    root = make_project(tmp_path_factory.mktemp("names") / "project", dict.fromkeys([*NAMES, *LEFT_ALONE], "\n"))
    code, out, err = run(root, "node", "scripts/check-file-names.mjs")
    assert code == 1, out + err
    *of_the_files, folders = err.splitlines()
    return dict(line.split(": ", 1) for line in of_the_files), folders


@pytest.mark.parametrize("file", NAMES)
def test_a_misplaced_file_is_reported(misplaced, file):
    assert NAMES[file] in misplaced[0][file]


def test_no_other_file_is_reported(misplaced):
    assert set(misplaced[0]) == set(NAMES)


def test_the_folders_are_listed_once_after_the_files(misplaced):
    folders = misplaced[1]
    assert "src/modules/<module>/domain, " in folders and "src/pages" in folders
    assert "src/entry.ts, src/proxy.ts" in folders and " src," not in folders
    assert "A new stack registers itself in architecture/stacks/" in folders


# --- What the project declares about itself: files -> part of the message

MODULE_MAP = "src/modules/module-map.json"
WEB = "architecture/stacks/web.json"


def web(**fields):
    return {WEB: json.dumps({"skill": "arch-web", "layer": "presentation", "packages": [], "kinds": ["routes"]} | fields)}


DECLARATIONS = {
    "module missing from the map": (
        {"src/modules/billing/billing.public-api.ts": "export const billing = 1;\n"},
        f'{MODULE_MAP} does not list the module "billing"',
    ),
    "circle in the map": (
        {MODULE_MAP: '{"catalog": ["ordering"], "ordering": ["catalog"]}'},
        f"{MODULE_MAP} has a circle: catalog -> ordering -> catalog",
    ),
    "unknown module in the map": (
        {MODULE_MAP: '{"catalog": [], "ordering": ["catalogue"]}'},
        f'{MODULE_MAP}: "ordering" uses "catalogue"',
    ),
    "text instead of a list in the map": (
        {MODULE_MAP: '{"catalog": [], "ordering": "catalog"}'},
        f'{MODULE_MAP}: "ordering" needs a list',
    ),
    "map that is not JSON": ({MODULE_MAP: "{"}, f"{MODULE_MAP}: "),
    "unknown field": (
        {WEB: '{"skill": "arch-web", "layer": "presentation", "packages": [], "kinds": ["routes"], "ownFolder": {}}'},
        f'{WEB}: "ownFolder" is not a field',
    ),
    "no skill": ({WEB: '{"layer": "presentation", "packages": [], "kinds": ["routes"]}'}, f'{WEB}: "skill" names'),
    "no kinds": ({WEB: '{"skill": "arch-web", "layer": "presentation", "packages": []}'}, f'{WEB}: "kinds" lists'),
    "unknown layer": (
        {WEB: '{"skill": "arch-web", "layer": "domain", "packages": [], "kinds": ["routes"]}'},
        f'{WEB}: "layer" is',
    ),
    "text instead of a list of packages": (
        {WEB: '{"skill": "arch-web", "layer": "presentation", "packages": "typescript", "kinds": ["routes"]}'},
        f'{WEB}: "packages" is a list',
    ),
    "own folder outside src": (
        {WEB: '{"skill": "arch-web", "layer": "presentation", "packages": [], "kinds": ["routes"], "ownFolders": {"pages": ["page"]}}'},
        f'{WEB}: "ownFolders" gives',
    ),
    "name of a folder of the contract": (
        {"architecture/stacks/http.json": '{"skill": "arch-http", "layer": "presentation", "packages": [], "kinds": ["routes"]}'},
        'architecture/stacks/http.json: "http" is a folder of the contract',
    ),
    "name of the folder for services outside": (
        {"architecture/stacks/external.json": '{"skill": "arch-mail", "layer": "infrastructure", "packages": [], "kinds": ["adapter"]}'},
        'architecture/stacks/external.json: "external" is a folder of the contract',
    ),
    "text instead of a list of checks": (web(checks="next typegen"), f'{WEB}: "checks" is a list of texts'),
    "an order with a folder that is not there": (
        web(ownFolders={"src/pages": ["page"]}, order=["src/pages", "src/feature"]),
        f'{WEB}: "order" names src/feature, which is not one of its "ownFolders"',
    ),
    "all of src kept apart": (web(ownFolders={"src": ["proxy"]}, apart=["src"]), f'{WEB}: "apart" names src, which is not one of its "ownFolders"'),
    "settings for ESLint that are not there": (
        web(lint="architecture/stacks/nothing.mjs"),
        f'{WEB}: "lint" names a file with ESLint settings, and architecture/stacks/nothing.mjs is not there',
    ),
    "checks that run beside the check": (
        web(checks=["node -v"]) | {"package.json": '{"type": "module", "scripts": {"stacks": "node scripts/check-stacks.mjs", "all": "pnpm run stacks && pnpm run check", "check": "pnpm run typecheck"}}'},
        f'{WEB}: nobody runs its "checks": begin the script "check" in package.json with "pnpm run stacks && "',
    ),
    "checks that nobody runs": (
        web(checks=["node -v"]) | {"package.json": '{"type": "module", "scripts": {"stacks": "node scripts/check-stacks.mjs", "check": "pnpm run typecheck"}}'},
        f'{WEB}: nobody runs its "checks": begin the script "check" in package.json with "pnpm run stacks && "',
    ),
}


@pytest.mark.parametrize("fault", DECLARATIONS)
def test_a_wrong_declaration_stops_the_check_and_names_the_file(tmp_path, fault):
    files, expected = DECLARATIONS[fault]
    code, out, err = run(make_project(tmp_path / "project", files), "node", "scripts/check-file-names.mjs")
    assert code == 1 and expected in err, out + err
    assert "    at " not in err, "a stack trace hides the message"


def test_the_checks_may_run_in_a_script_that_the_check_calls(tmp_path):
    scripts = {"check": "pnpm lint && pnpm --silent 'all:parts'", "all:parts": "pnpm run stacks", "stacks": "node scripts/check-stacks.mjs"}
    root = make_project(tmp_path / "project", {"package.json": json.dumps({"type": "module", "scripts": scripts})})
    sample = json.loads((root / WEB).read_text(encoding="utf-8"))
    (root / WEB).write_text(json.dumps(sample | {"checks": ["node -v"]}), encoding="utf-8")
    assert run(root, "node", "scripts/check-file-names.mjs") == (0, "file names ok\n", "")


def test_every_check_of_a_stack_runs_and_each_that_fails_is_named(tmp_path):
    root = make_project(tmp_path / "project", web(checks=["node -e process.exit(3)", "node -e console.log('the-second-ran')"]))
    code, out, err = run(root, "pnpm", "run", "--silent", "stacks")
    assert code == 1 and "the-second-ran" in out, out + err
    assert 'web: "node -e process.exit(3)" found something' in err and "console.log" not in err


def test_the_first_step_names_a_wrong_declaration_without_a_stack_trace(tmp_path):
    files, expected = DECLARATIONS["unknown field"]
    code, out, err = run(make_project(tmp_path / "project", files), "node", "scripts/check-stacks.mjs")
    assert code == 1 and expected in err and "    at " not in err, out + err


# --- Imports: fault -> file, code, broken rule

USES = 'import {{ {0} }} from "{1}";\n\nexport const used = {0};\n'
USES_TYPE = 'import type {{ {0} }} from "{1}";\n\nexport type Used = {0};\n'
IMPORTS = {
    "domain uses Node": (f"{ORDERING}/domain/a.rule.ts", USES.format("readFileSync", "node:fs"), "domain-knows-only-domain"),
    "domain uses a package": (f"{ORDERING}/domain/b.rule.ts", USES.format("vi", "vitest"), "domain-knows-only-domain"),
    "domain uses a package that is not installed": (
        f"{ORDERING}/domain/c.rule.ts", USES.format("z", "zod"), "domain-knows-only-domain"),
    "domain uses a shared adapter": (
        f"{ORDERING}/domain/d.rule.ts", USES.format("randomIds", "#shared/system.adapters"), "domain-knows-only-domain"),
    "domain uses the HTTP helpers": (
        f"{ORDERING}/domain/i.rule.ts", USES.format("textFrom", "#shared/http"), "domain-knows-only-domain"),
    "domain tells an event": (
        f"{ORDERING}/domain/j.rule.ts", USES.format("tell", "#shared/events"), "domain-knows-only-domain"),
    "domain does the work of a job": (
        f"{ORDERING}/domain/k.rule.ts", USES.format("forEachInTurn", "#shared/jobs"), "domain-knows-only-domain"),
    "a rule uses an example of the tests": (
        f"{ORDERING}/domain/l.rule.ts", USES.format("order", "./order.examples"), "examples-are-for-tests"),
    "value uses an entity": (
        f"{ORDERING}/domain/h.value.ts", USES_TYPE.format("Order", "./order.entity"), "values-know-no-entity"),
    "domain uses a port": (
        f"{ORDERING}/domain/e.rule.ts", USES_TYPE.format("Orders", "../application/ordering.ports"), "domain-knows-only-domain"),
    "use case uses an adapter": (
        f"{ORDERING}/application/a.use-case.ts", USES.format("inMemoryOrders", "../infrastructure/in-memory/orders.adapter"),
        "application-knows-only-domain-and-ports"),
    "use case uses a package": (
        f"{ORDERING}/application/b.use-case.ts", USES.format("vi", "vitest"), "application-knows-only-domain-and-ports"),
    "use case uses the HTTP helpers": (
        f"{ORDERING}/application/e.use-case.ts", USES.format("textFrom", "#shared/http"), "application-knows-only-domain-and-ports"),
    "use case asks a service outside": (
        f"{ORDERING}/application/f.use-case.ts", USES.format("askOutside", "#shared/outside"), "application-knows-only-domain-and-ports"),
    "use case tells an event by itself": (
        f"{ORDERING}/application/g.use-case.ts", USES.format("tell", "#shared/events"), "application-knows-only-domain-and-ports"),
    "use case calls a use case": (
        f"{ORDERING}/application/c.use-case.ts", USES.format("buyProduct", "./buy-product.use-case"), "use-cases-do-not-call-each-other"),
    "step calls a use case": (
        f"{ORDERING}/application/c.step.ts", USES.format("buyProduct", "./buy-product.use-case"), "use-cases-do-not-call-each-other"),
    "use case uses another module": (
        f"{ORDERING}/application/d.use-case.ts", USES_TYPE.format("Catalog", "#modules/catalog/catalog.public-api"),
        "only-infrastructure-calls-other-modules"),
    "door shows the domain": (
        "src/modules/catalog/extra.public-api.ts", USES_TYPE.format("Price", "./domain/price.entity"), "public-api-shows-only-the-application"),
    "status table uses the domain": (
        f"{ORDERING}/presentation/http/a.http.ts", USES.format("placeOrder", "../../domain/order.entity"), "presentation-enters-by-the-public-api"),
    "route uses a use case": (
        f"{ORDERING}/presentation/web/a.routes.ts", USES.format("buyProduct", "../../application/buy-product.use-case"),
        "presentation-enters-by-the-public-api"),
    "adapter uses presentation": (
        f"{ORDERING}/infrastructure/in-memory/a.adapter.ts", USES.format("orderingRoutes", "../../presentation/http/ordering.http"),
        "infrastructure-ignores-presentation"),
    "adapter reaches into another module": (
        f"{ORDERING}/infrastructure/catalog/a.adapter.ts", USES_TYPE.format("CatalogNeeds", "#modules/catalog/application/catalog.ports"),
        "other-modules-only-through-the-public-api"),
    "adapter builds another module": (
        f"{ORDERING}/infrastructure/catalog/b.adapter.ts", USES.format("createCatalog", "#modules/catalog/catalog.public-api"),
        "other-modules-by-type-only"),
    "adapter uses a module the map does not allow": (
        "src/modules/catalog/infrastructure/ordering/a.adapter.ts", USES_TYPE.format("Ordering", "#modules/ordering/ordering.public-api"),
        "catalog-uses-only-[]"),
    "test of a door builds a module the map does not allow": (
        "src/modules/catalog/a.public-api.spec.ts", USES.format("createOrdering", "#modules/ordering/ordering.public-api"),
        "catalog-uses-only-[]"),
    "test of a door reaches into another module": (
        f"{ORDERING}/a.public-api.spec.ts", USES.format("findPrice", "#modules/catalog/application/find-price.use-case"),
        "tests-build-other-modules-as-a-host-does"),
    "test of an adapter builds another module": (
        f"{ORDERING}/infrastructure/catalog/a.adapter.spec.ts", USES.format("createCatalog", "#modules/catalog/catalog.public-api"),
        "other-modules-by-type-only"),
    "host uses the domain": (
        "src/hosts/a.host.ts", USES.format("placeOrder", "#modules/ordering/domain/order.entity"), "host-does-not-reach-into-the-core"),
    "route uses a host": (
        f"{ORDERING}/presentation/web/b.routes.ts", USES.format("createShopSite", "#hosts/web-shop.host"), "modules-and-shared-know-no-host"),
    "shared uses a module": (
        "src/shared/a.value.ts", USES_TYPE.format("Catalog", "#modules/catalog/catalog.public-api"), "shared-knows-no-module"),
    "two rules import each other": (
        f"{ORDERING}/domain/f.rule.ts", 'import { second } from "./g.rule";\n\nexport const first = (): unknown => second;\n', "no-circle"),
    "short name that leads nowhere": (
        f"{ORDERING}/infrastructure/in-memory/b.adapter.ts", USES.format("nothing", "#shared/nothing"), "every-import-is-found"),
    "adapter uses the files of a stack": (
        f"{ORDERING}/infrastructure/in-memory/c.adapter.ts", USES.format("respondWith", "#shared/web-responses"), "nothing-else-relies-on-web"),
    "adapter uses the package of a stack": (
        f"{ORDERING}/infrastructure/in-memory/d.adapter.ts", USES.format("version", "typescript"), "web-packages-stay-in-its-folders"),
    "adapter uses a package of a stack that the checker cannot find": (
        f"{ORDERING}/infrastructure/in-memory/e.adapter.ts", USES.format("serve", "pretend-framework/server"), "web-packages-stay-in-its-folders"),
    "route uses the database package": (
        f"{ORDERING}/presentation/web/c.routes.ts", USES.format("DatabaseSync", "node:sqlite"), "filedb-packages-stay-in-its-folders"),
    "page builds a module": (
        "src/pages/a/page.ts", USES.format("createOrdering", "#modules/ordering/ordering.public-api"), "web-folders-only-connect"),
    "page opens the modules itself": (
        "src/pages/c/page.ts", USES.format("createShopModules", "#hosts/shop.modules"), "web-folders-only-connect"),
    "page uses an adapter": (
        "src/pages/b/page.ts", USES.format("inMemoryOrders", "#modules/ordering/infrastructure/in-memory/orders.adapter"),
        "web-folders-only-connect"),
    "a file directly in src builds a module": (
        "src/proxy.ts", USES.format("createOrdering", "#modules/ordering/ordering.public-api"), "web-folders-only-connect"),
    "an adapter uses a file directly in src": (
        f"{ORDERING}/infrastructure/in-memory/f.adapter.ts", USES.format("site", "../../../../entry"), "nothing-else-relies-on-web"),
    "a feature looks up to a page": (
        "src/features/orders/a.ts", USES.format("page", "../../pages/orders/page"), "web-features-does-not-look-up"),
    "a feature uses another one": ("src/features/orders/b.ts", USES.format("priceTag", "../prices/price-tag"), "web-features-stay-apart"),
}
SECOND_FILE_OF_THE_CIRCLE = f"{ORDERING}/domain/g.rule.ts"
ALLOWED_IMPORTS = {
    "src/modules/catalog/domain/price.entity.ts": "export type Price = { readonly cents: number };\n",
    "src/shared/clock.ports.ts": "export type Clock = { now(): Date };\n",
    f"{ORDERING}/application/probe.ports.ts": USES_TYPE.format("Clock", "#shared/clock.ports"),
    f"{ORDERING}/application/probe.use-case.ts": USES_TYPE.format("BuyProductRequest", "./buy-product.use-case"),
    f"{ORDERING}/application/job.use-case.ts": USES.format("forEachInTurn", "#shared/jobs"),
    f"{ORDERING}/application/finish.step.ts": USES.format("accept", "#shared/result"),
    f"{ORDERING}/application/start.use-case.ts": USES.format("used", "./finish.step"),
    f"{ORDERING}/application/both.use-case.ts": USES_TYPE.format("Together", "#shared/together"),
    f"{ORDERING}/domain/probe.rule.spec.ts": """import { randomUUID } from "node:crypto";
import { inMemoryOrders } from "../infrastructure/in-memory/orders.adapter";

export const used = [randomUUID, inMemoryOrders];
""",
    f"{ORDERING}/ordering.public-api.spec.ts": """import { createCatalog } from "#modules/catalog/catalog.public-api";
import { inMemoryProducts } from "#modules/catalog/infrastructure/in-memory/products.adapter";
import { catalogPrices } from "./infrastructure/catalog/prices.adapter";

export const prices = catalogPrices(createCatalog({ products: inMemoryProducts({ book: 1500 }) }));
""",
    f"{ORDERING}/presentation/web/signature.routes.ts": """import "a-package-that-is-not-installed";
import { createHmac } from "node:crypto";

export const used = createHmac;
""",
    "src/pages/d/page.ts": USES.format("orderLine", "#features/orders/order-line"),
    "src/features/orders/order-list.ts": USES.format("orderLine", "./order-line"),
}


@pytest.fixture(scope="session")
def imports(tmp_path_factory):
    files = {file: code for file, code, _ in IMPORTS.values()} | ALLOWED_IMPORTS
    files[SECOND_FILE_OF_THE_CIRCLE] = 'import { first } from "./f.rule";\n\nexport const second = (): unknown => first;\n'
    root = make_project(tmp_path_factory.mktemp("imports") / "project", files)
    _, out, err = run(root, "node_modules/.bin/depcruise", "src", "--config", ".dependency-cruiser.cjs", "--output-type", "json")
    assert out, err
    broken = {}
    for violation in json.loads(out)["summary"]["violations"]:
        broken.setdefault(violation["from"], set()).add(violation["rule"]["name"])
    return root, broken


@pytest.mark.parametrize("fault", IMPORTS)
def test_a_planted_import_breaks_the_right_rule(imports, fault):
    file, _, rule = IMPORTS[fault]
    assert rule in imports[1].get(file, set())


def test_no_other_file_breaks_an_import_rule(imports):
    planted = {file for file, _, _ in IMPORTS.values()} | {SECOND_FILE_OF_THE_CIRCLE}
    assert {file: rules for file, rules in imports[1].items() if file not in planted} == {}


def import_rules(root):
    _, out, err = run(root, "node", "-p", "JSON.stringify(require('./.dependency-cruiser.cjs').forbidden)")
    assert out, err
    return json.loads(out)


def test_every_import_rule_was_seen_to_fire(imports):
    root, broken = imports

    def without_names(rule):
        rule = re.sub(r"^(catalog|ordering)-uses-only-.*", "<module>-uses-only-[...]", rule)
        return re.sub(r"\b(web|filedb)\b", "<stack>", rule)

    declared = {without_names(rule["name"]) for rule in import_rules(root)}
    assert declared == {without_names(rule) for rules in broken.values() for rule in rules}


def test_every_import_rule_says_what_to_do_instead(imports):
    only_a_pointer = re.compile(r"(The skill \S+ says how to do this\.)?")
    assert [rule["name"] for rule in import_rules(imports[0]) if only_a_pointer.fullmatch(rule.get("comment", ""))] == []


def test_the_types_of_a_stacks_package_stay_in_its_folders_too(imports):
    rule = next(rule for rule in import_rules(imports[0]) if rule["name"] == "web-packages-stay-in-its-folders")
    assert any(re.search(path, "node_modules/@types/typescript/index.d.ts") for path in rule["to"]["path"])


def test_the_import_checker_reads_the_same_declarations(tmp_path):
    files, expected = DECLARATIONS["module missing from the map"]
    code, out, err = run(make_project(tmp_path / "project", files), "pnpm", "run", "--silent", "arch")
    assert code != 0 and expected in out + err


# --- How the core is written: part of the message -> faults

THREE_FLAGS = "{ paid, gift, held }: { readonly paid: boolean; readonly gift: boolean; readonly held: boolean }"
IN_A_RULE = {
    "Write not(...)": [
        "export const isOpen = (isPaid: boolean): boolean => !isPaid;",
        "/* eslint-disable */\nexport const isOpen = (isPaid: boolean): boolean => !isPaid;",
    ],
    "Write isMissing": [
        "export const isNew = (paidAt: Date | null): boolean => paidAt === null;",
        "export const isNew = (paidAt: Date | null): boolean => paidAt == null;",
        "export const isNew = (paidAt?: Date): boolean => undefined === paidAt;",
        'export const isNew = (paidAt?: Date): boolean => typeof paidAt === "undefined";',
    ],
    "Name the condition": [
        'export const isOpen = (status: string): boolean => status !== "paid";',
        "export const isOld = (paidAt: Date | null): boolean => paidAt != null;",
    ],
    "instead of comparing inside not(...)": [
        'import { not } from "#shared/words";\n\nexport const isOpen = (status: string): boolean => not(status === "paid");',
        f'import {{ not }} from "#shared/words";\n\nexport const canWait = ({THREE_FLAGS}): boolean => not(paid && gift && held);',
    ],
    "Write the condition itself": [
        "export const isPaid = ({ paid }: { readonly paid: boolean }): boolean => paid === true;",
        "export const isOpen = ({ paid }: { readonly paid: boolean }): boolean => paid === false;",
    ],
    "one if per branch": [
        'export const label = ({ paid }: { readonly paid: boolean }): string =>\n  paid\n    ? "paid"\n    : "open";',
    ],
    "name the default": [
        'export const label = (name: string | null): string => name ?? "guest";',
        'export function label(name: string | null): string {\n  let shown = name;\n  shown ??= "guest";\n  return shown;\n}',
    ],
    "Ask isMissing": ["export const city = (home: { readonly city: string } | null): string | undefined => home?.city;"],
    "its own name": [
        f"export const canShip = ({THREE_FLAGS}): boolean => (paid && gift) || held;",
        f"export const canShip = ({THREE_FLAGS}): boolean => (paid || gift) && held;",
    ],
    "Give the condition a name": [
        f'export function label({THREE_FLAGS}): string {{\n  if (paid && held) return "held";\n  return `${{gift}}`;\n}}',
    ],
    "for...of": [
        "export function sumTo(count: number): number {\n  let sum = 0;\n"
        "  for (let step = 0; step < count; step += 1) sum += step;\n  return sum;\n}",
        "export function firstKey(prices: Readonly<Record<string, number>>): string | null {\n  for (const key in prices) return key;\n  return null;\n}",
        "export function halved(count: number): number {\n  let rest = count;\n  while (rest > 1) rest = rest / 2;\n  return rest;\n}",
        "export function halved(count: number): number {\n  let rest = count;\n  do rest = rest / 2;\n  while (rest > 1);\n  return rest;\n}",
    ],
    "true/false argument": [
        'export function label(isPaid: boolean): string {\n  if (isPaid) return "paid";\n  return "open";\n}',
        'export function label(isPaid: boolean = false): string {\n  if (isPaid) return "paid";\n  return "open";\n}',
        'export function label(isPaid = false): string {\n  if (isPaid) return "paid";\n  return "open";\n}',
        "export type Shop = { readonly open: (isLate: boolean) => void };",
        "export type Shop = { open(isLate: boolean): void };",
        "export type Shop = { (isLate: boolean): void };",
    ],
    "a row of the database has every field": [
        'export type Sale = { readonly id: string } | { readonly id: string; readonly toldAt: Date };\n\nexport function isTold(sale: Sale): boolean {\n  return "toldAt" in sale;\n}',
    ],
    "strict-boolean-expressions": [
        'export function label(name: string): string {\n  if (name) return name;\n  return "guest";\n}',
        'export function label(paidAt: Date | null): string {\n  if (paidAt) return "paid";\n  return "open";\n}',
        'export function label(count: number): string {\n  if (count) return "some";\n  return "none";\n}',
    ],
    "no-non-null-assertion": ["export const year = (paidAt: Date | null): number => paidAt!.getFullYear();"],
    "max-params": ["export const total = (price: number, count: number, tax: number, fee: number): number => price * count + tax + fee;"],
    "max-depth": [
        "export function firstOpen(groups: readonly (readonly { readonly open: boolean; readonly id: string }[])[]): string | null {\n"
        "  for (const group of groups) {\n    for (const order of group) {\n      if (order.open) return order.id;\n    }\n  }\n"
        "  return null;\n}",
    ],
    "id-length": ["export const double = (n: number): number => n * 2;"],
    "instead of renaming it here": [
        'import { isBlank as hasNoText } from "#shared/words";\n\nexport const isNameless = (name: string): boolean => hasNoText(name);',
    ],
    "import it from there": [
        'import type { Order } from "./order.entity";\n\nexport type { Order };',
        'export { isBlank } from "#shared/words";',
        'export * from "./order.entity";',
    ],
    "no-duplicate-imports": [
        'import type { Result } from "#shared/result";\nimport { accept } from "#shared/result";\n\nexport const paid = (): Result<number, string> => accept(1);',
    ],
    "start it with 'Why:'": [
        "// The window is 7 days.\nexport const COOLING_OFF_DAYS = 7;",
        "export const COOLING_OFF_DAYS = 7; // days",
        "/** Says when an order may be cancelled. */\nexport const COOLING_OFF_DAYS = 7;",
        "// Why: consumer law sets this limit.\nexport const COOLING_OFF_DAYS = 7; // days",
    ],
    "Return reject(...)": ['export function amountOf(cents: number): number {\n  if (cents < 0) throw new Error("negative");\n  return cents;\n}'],
    "clock port": [
        "export const today = (): Date => new Date();",
        "export const isLate = (due: Date): boolean => Date.now() > due.getTime();",
        "export const today = (): string => Date();",
    ],
    "Take it from a port": ["export const draw = (): number => Math.random();"],
    "no-restricted-globals": [
        f"export const used = (): unknown => {name};"
        for name in ["fetch", "crypto", "process", "console", "performance", "setTimeout", "setInterval", "globalThis.crypto"]
    ],
    "it never waits": [
        "export const loaded = async (price: number) => price;",
        "export const loaded = (price: number): Promise<number> => Promise.resolve(price);",
        "export const price = await Object.freeze(3);",
    ],
    "readonly type": ["export class Cart {}", "export const Cart = class {};"],
    "Return a new value": [
        'export function pay(order: { status: string }): void {\n  order.status = "paid";\n}',
        "export function add(line: { count: number }): void {\n  line.count++;\n}",
        "export function clear(order: { note?: string }): void {\n  delete order.note;\n}",
        'export function pay(order: { readonly status: string }): unknown {\n  return Object.assign(order, { status: "paid" });\n}',
    ],
    "Keep nothing between two calls": [
        "let given = 0;\n\nexport function nextNumber(): number {\n  given = given + 1;\n  return given;\n}",
        "export let given = 0;",
    ],
    "Make a new Date": [
        "export function addDay(day: Date): Date {\n  day.setDate(day.getDate() + 1);\n  return day;\n}",
        "export function atNoon(day: Date): Date {\n  day.setUTCHours(12);\n  return day;\n}",
    ],
    "Mark the field readonly": ["export type Line = { count: number };"],
    "nobody notices that it was forgotten": [
        "export type Found = { readonly closedDay?: string | null };",
        "export type Found = { readonly courts: readonly { readonly closedDay?: string }[] };",
        "export const settled = (charge: string, closedDay?: string): string => [charge, closedDay].join();",
        "export const settled = ({ charge }: { readonly charge?: string }): string => String(charge);",
    ],
    "Write readonly before the list": [
        "export type Cart = { readonly notes: string[] };",
        "export type Cart = { readonly notes: readonly string[][] };",
        "export type Notes = string[];",
        "export type Cart = { readonly notes: Array<string> };",
        "export type Cart = { readonly prices: Map<string, number> };",
        "export type Cart = { readonly tags: Set<string> };",
        "export type Cart = { readonly ends: [number, number] };",
        "export const countOf = (names: string[]): number => names.length;",
    ],
    "Only the file that declares": [
        'import type { OrderId } from "./order.entity";\n\n' + cast
        for cast in [
            "export const read = (text: string): OrderId => text as OrderId;",
            "export const read = (text: string): OrderId => <OrderId>text;",
            "export const read = (texts: readonly string[]): readonly OrderId[] => texts as readonly OrderId[];",
            "export const read = (text: string): OrderId => text as\n  (OrderId);",
            "export const read = (text: string): string => `${text as OrderId}`;",
            "export type Read = { readonly id: OrderId };\n\nexport const read = (text: string): Read | OrderId => text as Read | OrderId;",
        ]
    ],
}
ORDER_TYPE = 'import type { Order } from "../domain/order.entity";\n\n'
GREET = 'export async function greet(): Promise<string> {\n  return "hello";\n}'
IN_A_USE_CASE = {
    "no-restricted-globals": [
        "export function shopName(): string | undefined {\n  return process.env.SHOP;\n}",
        'export async function loadRates(): Promise<unknown> {\n  return fetch("https://rates.test");\n}',
        'export function report(): void {\n  console.log("sold");\n}',
        "export function later(task: () => void): void {\n  setTimeout(task);\n}",
    ],
    "does not calculate": [
        "export function totalOf({ price, count }: { readonly price: number; readonly count: number }): number {\n  return price * count;\n}",
        f"export const canShip = ({THREE_FLAGS}): boolean => paid && gift && held;",
        "export function rest(paid: number, refunded: number): number {\n  let left = paid;\n  left -= refunded;\n  return left;\n}",
        "export function next(count: number): number {\n  let more = count;\n  more++;\n  return more;\n}",
        "export const owed = (paid: number): number => -paid;",
    ],
    "exports one function": [
        "export class Greet {}",
        f'{GREET}\n\nexport async function leave(): Promise<string> {{\n  return "bye";\n}}',
        f'{GREET}\n\nexport const GREETING = "hello";',
        f"{GREET.removeprefix('export ')}\n\nexport {{ greet }};",
        f"export default {GREET.removeprefix('export ')}",
        'export * from "../domain/order.entity";',
        "export type GreetRequest = { readonly name: string };",
        "export async function greet(name: string, place: string, day: string): Promise<string> {\n  return `${name}, ${place}, ${day}`;\n}",
    ],
    "name it in domain/": ["export function pageSize(): number {\n  return 20;\n}"],
    "Return a promise": [
        'export function greeting(): string {\n  return "hello";\n}',
        'export const greeting = (): string => "hello";',
    ],
    "explicit-module-boundary-types": ['export function greeting() {\n  return "hello";\n}'],
    "instead of renaming it here": [
        'import type { Order as Basket } from "../domain/order.entity";\n\nexport const nameOf = (basket: Basket): string => basket.id;',
    ],
    "Return plain data": [
        ORDER_TYPE + "export function same(order: Order): Order {\n  return order;\n}",
        ORDER_TYPE + "export const same = async (order: Order): Promise<Order> => order;",
        ORDER_TYPE + f"{GREET}\n\nexport type {{ Order }};",
        f'{GREET}\n\nexport type {{ Order }} from "../domain/order.entity";',
        "export async function dayOf(moment: string): Promise<Date> {\n  return new Date(moment);\n}",
    ],
    "Only the file that declares": [
        'import type { OrderId } from "../domain/order.entity";\n\n'
        "export function read(text: string): string {\n  const orderId = text as OrderId;\n  return orderId;\n}",
    ],
}


IN_A_PORT = {"readonly type": ["export abstract class Orders {}"]}
IN_A_VIEW = {
    "Return plain data": [
        "export type OrderView = { readonly paidAt: Date };",
        "export type OrderView = { readonly visits: readonly (Date | null)[] };",
        ORDER_TYPE + "export type OrderView = { readonly order: Order };",
        ORDER_TYPE + "export interface OrderView {\n  readonly orders: readonly Order[];\n}",
        ORDER_TYPE + "export interface OrderView extends Order {}",
        'import { placeOrder } from "../domain/order.entity";\n\nexport type Place = { readonly result: ReturnType<typeof placeOrder> };',
        'import type * as domain from "../domain/order.entity";\n\nexport type OrderView = { readonly order: domain.Order };',
        ORDER_TYPE + "export type { Order };",
        'export type { Order } from "../domain/order.entity";',
        'export * from "../domain/order.entity";',
    ],
}


def faulty_files():
    """Each fault in a file of its own: test id -> file, code, part of the message."""
    tables = [("domain", "rule", IN_A_RULE), ("application", "use-case", IN_A_USE_CASE), ("application", "step", IN_A_USE_CASE), ("application", "ports", IN_A_PORT), ("application", "view", IN_A_VIEW)]
    faults = [(layer, kind, *item) for layer, kind, table in tables for item in table.items()]
    return {
        f"{kind}, {expected}, {code_number}": (f"{ORDERING}/{layer}/fault-{fault_number}-{code_number}.{kind}.ts", code, expected)
        for fault_number, (layer, kind, expected, codes) in enumerate(faults)
        for code_number, code in enumerate(codes, start=1)
    }


DOMAIN_FILES = [*(f"{ORDERING}/domain/every.{kind}.ts" for kind in ["entity", "value", "rule", "events"]), "src/shared/every.value.ts"]
APPLICATION_FILES = [*(f"{ORDERING}/application/every.{kind}.ts" for kind in ["use-case", "step", "ports", "view"]), "src/shared/every.ports.ts"]
IN_EVERY_KIND = """// sorted
export class Qty {}

export type Line = { count: number };

export type Found = { readonly closedDay?: string };

export const isOpen = ({ paid }: { readonly paid: boolean }): boolean => !paid;"""
FAULTY = faulty_files() | {"a rule that a stack brings": ("src/pages/e/page.ts", 'alert("x");', "no-alert")} | {
    f"{file.removeprefix('src/')}, {expected}": (file, IN_EVERY_KIND, expected)
    for files, messages in [
        (DOMAIN_FILES + APPLICATION_FILES, ["start it with 'Why:'", "readonly type", "Write not(...)", "nobody notices that it was forgotten"]),
        (DOMAIN_FILES, ["Mark the field readonly"]),
    ]
    for file in files
    for expected in messages
}


def examples_in(skill):
    """The code blocks of a skill that start with their file name or path, such as `// loan.entity.ts`."""
    text = (ARCH_DIR / skill / "SKILL.md").read_text(encoding="utf-8")
    return dict(re.findall(r"```typescript\n// (\S+)\n(.*?)```", text, re.DOTALL))


DOMAIN_EXAMPLE = {f"{ORDERING}/domain/{name}": code for name, code in examples_in("arch-domain").items()}
TICKETS = "src/modules/tickets"
APPLICATION_EXAMPLE = {f"{TICKETS}/{path}": code for path, code in examples_in("arch-application").items() if not path.startswith("src/")}
REWARDS = Path(__file__).parent / "rewards-module"
REWARDS_MODULE = {f"src/modules/rewards/{file.relative_to(REWARDS)}": file.read_text(encoding="utf-8") for file in REWARDS.rglob("*.ts")}


def two_modules_one_change():
    """The lines of arch-application on `together` stand in a use case, so they have no path."""
    text = (ARCH_DIR / "arch-application/SKILL.md").read_text(encoding="utf-8")
    together, = re.findall(r"as `(Together<.*?>)` from `#shared/together`", text)
    lines, = re.findall(r"```typescript\n(const reserved = await together.*?)```", text, re.DOTALL)
    return {f"{TICKETS}/application/reserve-with-voucher.use-case.ts": f"""import {{ accept, isRejected, type Result }} from "#shared/result";
import type {{ Together }} from "#shared/together";
import type {{ BuyerAtShow, BuyerId, SaleChange, ShowId }} from "../domain/sale.entity";
import type {{ SaleStore }} from "./tickets.ports";

type Reserved = SaleChange & {{ readonly vouchersToUse: readonly string[] }};
type Vouchers = {{ useVouchers(asked: {{ readonly codes: readonly string[] }}): Promise<Result<void, "voucher-is-used">> }};
export type ReserveRequest = {{ readonly showId: ShowId; readonly buyerId: BuyerId; readonly codes: readonly string[] }};
export type ReserveNeeds = {{ readonly together: {together} }};

export async function reserveWithVoucher(asked: ReserveRequest, {{ together }}: ReserveNeeds): Promise<Result<{{ readonly saleId: string }}, "show-is-sold-out" | "voucher-is-used">> {{
const {{ showId, buyerId }} = asked;
{lines}if (isRejected(reserved)) return reserved;
return accept({{ saleId: reserved.value.sale.id }});
}}

declare function seatReserved(asked: ReserveRequest, found: BuyerAtShow): Result<Reserved, "show-is-sold-out">;
"""}


IN_MEMORY = "infrastructure/in-memory/sales.adapter.ts"
TICKETS_MODULE = Path(__file__).parent / "tickets-module"
REST_OF_THE_APPLICATION_EXAMPLE = {
    f"{TICKETS}/{file.relative_to(TICKETS_MODULE)}": file.read_text(encoding="utf-8") for file in TICKETS_MODULE.rglob("*.ts")
} | {
    f"{TICKETS}/application/sale.view.ts": "export type SaleView = { readonly saleId: string; readonly showId: string; readonly priceSatang: number; readonly receipt: string };\n",
}
ALLOWED_CODE = DOMAIN_EXAMPLE | APPLICATION_EXAMPLE | REST_OF_THE_APPLICATION_EXAMPLE | {
    f"{ORDERING}/domain/renewal.rule.ts": """import { accept, reject, type Result } from "#shared/result";
import { not } from "#shared/words";
import { daysAfter, type Loan } from "./loan.entity";

const RENEWAL_DAYS = 14;
const MOST_RENEWALS = 2;

export function renewalOf(loan: Loan): Result<Loan, "no-renewals-left"> {
  if (not(hasRenewalsLeft(loan))) return reject("no-renewals-left", { mostRenewals: MOST_RENEWALS });
  return accept({ ...loan, dueAt: daysAfter(loan.dueAt, RENEWAL_DAYS), renewals: loan.renewals + 1 });
}

function hasRenewalsLeft({ renewals }: Loan): boolean {
  return renewals < MOST_RENEWALS;
}
""",
    f"{ORDERING}/domain/loan.entity.ts": """export type Loan = { readonly dueAt: Date; readonly renewals: number };

export const daysAfter = (moment: Date, days: number): Date => new Date(moment.getTime() + days);
""",
    f"{ORDERING}/domain/allowed.rule.ts": """// Why: consumer law sets this limit; do not shorten it.
export const COOLING_OFF_DAYS = 7;

// Why: the card company sends the rest of a payment later,
// so an order may be shipped before it is paid in full.
export const DEPOSIT = 0.2;

/** Why: the tax office asks for whole numbers. */
export const wholePrice = (price: number): number => Math.trunc(price) + Math.cbrt(price) + Math.hypot(price);
export const angles = (side: number): readonly number[] => [Math.asin(side), Math.acos(side), Math.atan(side), Math.atan2(side, 1)];

/*
 * Why: a shop in another country sends its texts in capitals.
 */
export const sameText = (name: string, other: string): boolean => name.localeCompare(other) === 0;

export type ItemOf<List> = List extends readonly (infer Item)[] ? Item : List;
export type Prices = { readonly rows: readonly (readonly number[])[]; readonly byName: ReadonlyMap<string, number> };
export type Matcher = (name: string) => boolean;

export function longNames(names: readonly string[]): readonly string[] {
  const found: string[] = [];
  let longest = 0;
  for (const name of names) {
    const isLongest: boolean = name.length > longest;
    if (isLongest) found.push(name);
    longest = Math.max(longest, name.length);
  }
  return found;
}

export function planName({ isTrial }: { readonly isTrial: boolean }): string {
  if (isTrial) return "trial";
  return "full";
}

export type Plan = "trial" | "full";
export const plansIn = (names: readonly string[]): readonly Plan[] => names as readonly Plan[];
export const priceList = (prices: unknown): Readonly<Record<Plan, number>> => prices as Record<Plan, number>;

export type Address = { readonly street: string; readonly floor: number | null };
export const STATUSES = ["open", "paid"] as const;
export const GREETING = "wow! === null ? : ??";

export interface Receipt {
  readonly number: string;
}

export const receiptFrom = (text: string): Receipt => ({ number: text }) as Receipt;
""",
    f"{ORDERING}/domain/allowed.rule.spec.ts": "export const anything = (n?: number) => (n ? !n : new Date());\n",
    f"{ORDERING}/application/allowed.view.ts": """import { daysAfter, type Loan } from "../domain/loan.entity";

export type LoanView = { readonly daysAfter: string };

export const viewLoan = (loan: Loan): LoanView => ({ daysAfter: daysAfter(loan.dueAt, 1).toISOString() });
""",
    f"{ORDERING}/application/allowed.use-case.ts": """export type GreetRequest = { readonly name?: string; readonly friends: readonly { readonly nickname?: string }[] };

export const greet = ({ name }: GreetRequest): Promise<string> => Promise.resolve(["hello", name].join());
""",
    f"{ORDERING}/infrastructure/in-memory/allowed.adapter.ts": "export const name = (text?: string) => text?.trim() ?? process.env.NAME;\n",
}


@pytest.fixture(scope="session")
def lint(tmp_path_factory):
    files = {file: f"{code}\n" for file, code, _ in FAULTY.values()} | ALLOWED_CODE
    root = make_project(tmp_path_factory.mktemp("lint") / "project", files)
    code, out, err = run(root, "node_modules/.bin/eslint", "src", "--format", "json")
    assert code == 1, out + err
    messages = {
        Path(file["filePath"]).resolve().relative_to(root.resolve()).as_posix(): [f"{one['ruleId']} {one['message']}" for one in file["messages"]]
        for file in json.loads(out)
    }
    return root, messages


@pytest.mark.parametrize("fault", FAULTY)
def test_a_planted_fault_is_reported_by_the_right_lint_rule(lint, fault):
    file, _, expected = FAULTY[fault]
    messages = lint[1][file]
    assert any(expected in message for message in messages), messages


def test_allowed_code_gets_no_message(lint):
    faulty = {file for file, _, _ in FAULTY.values()}
    assert {file: messages for file, messages in lint[1].items() if messages and file not in faulty} == {}


@pytest.mark.parametrize("file", [f"{ORDERING}/domain/order.entity.ts", f"{ORDERING}/application/buy-product.use-case.ts", f"{ORDERING}/application/order.view.ts"])
def test_every_lint_rule_that_is_on_was_seen_to_fire(lint, file):
    root, reported = lint
    _, out, _ = run(root, "node_modules/.bin/eslint", "--print-config", file)
    seen = "\n".join(message for messages in reported.values() for message in messages)
    rules = {name: options for name, (severity, *options) in json.loads(out)["rules"].items() if severity == 2}
    forbidden_code = [one["message"] for one in rules.pop("no-restricted-syntax")]
    assert [expected for expected in [*rules, *forbidden_code] if expected not in seen] == []


# --- What nobody needs: file -> part of the message, or None when it stays without a message

PARCELS = f"{ORDERING}/domain/parcel.rule.ts"
CRATES = f"{ORDERING}/domain/crate.rule.ts"
LEFT_OVER = {
    PARCELS: """import type { Order } from "./order.entity";

export const MOST_GRAMS = 9000;

export type ParcelRejection = "parcel-is-too-heavy";
export type OldRejection = "parcel-is-old";

export function isTooHeavy(grams: number): boolean {
  return grams > MOST_GRAMS;
}

export function gramsOf(pieces: number): number {
  return pieces * 250 + 17;
}

export function boxesFor(pieces: number): number {
  return Math.ceil(pieces / 12);
}

function isBig(grams: number): boolean {
  return grams > 1000 && isTooHeavy(grams);
}

function isEmptyParcel(order: Order): boolean {
  return Object.keys(order).length === 0;
}

const MOST_LETTERS = 40;

function fitsOnParcel(text: string): boolean {
  return text.length > 0 && text.length <= MOST_LETTERS;
}

export const parcelFits = (order: Order, grams: number, text: string): ParcelRejection | boolean => isBig(grams) || isEmptyParcel(order) || fitsOnParcel(text);
""",
    f"{ORDERING}/domain/parcel.rule.spec.ts": 'import { boxesFor, MOST_GRAMS } from "./parcel.rule";\n\nexport const tried = [boxesFor(1), MOST_GRAMS];\n',
    CRATES: """import { isTooHeavy } from "./parcel.rule";

type Crate = { readonly id: string };

function isLarge(weight: number): boolean {
  return weight > 1000 && isTooHeavy(weight);
}

function isEmptyCrate(crate: Crate): boolean {
  return Object.keys(crate).length === 0;
}

const MOST_LETTERS = 100;

function fitsOnCrate(text: string): boolean {
  return text.length > 0 && text.length <= MOST_LETTERS;
}

export const crateFits = (crate: Crate, grams: number, text: string): boolean => isLarge(grams) || isEmptyCrate(crate) || fitsOnCrate(text);
""",
    f"{ORDERING}/domain/crate.rule.spec.ts": "",
    f"{ORDERING}/application/pack.use-case.ts": 'import { crateFits } from "../domain/crate.rule";\nimport { parcelFits } from "#modules/ordering/domain/parcel.rule";\n\nexport const pack = [crateFits, parcelFits];\n',
    f"{ORDERING}/infrastructure/in-memory/pack.adapter.ts": 'import { pack } from "../../application/pack.use-case";\nimport { post } from "../../application/post.use-case";\nimport { postLate } from "../../application/post-late.use-case";\n\nexport const packer = [pack, post, postLate];\n',
    f"{ORDERING}/application/weigh.step.ts": "export const weigh = 1;\n",
    f"{ORDERING}/application/stamp.step.ts": "export const stamp = 2;\n",
    f"{ORDERING}/application/stamp.step.spec.ts": 'import { stamp } from "./stamp.step";\nimport { weigh } from "./weigh.step";\n\nexport const tried = [stamp, weigh];\n',
    f"{ORDERING}/application/post.use-case.ts": 'import { stamp } from "./stamp.step";\nimport { weigh } from "./weigh.step";\n\nexport const post = [stamp, weigh];\n',
    f"{ORDERING}/application/post-late.use-case.ts": 'import { stamp } from "./stamp.step";\n\nexport const postLate = stamp;\n',
    "src/modules/billing/domain/bill.rule.ts": "export const MOST_BILLS = 3;\n",
}


@pytest.fixture(scope="session")
def left_over(tmp_path_factory):
    root = make_project(tmp_path_factory.mktemp("left") / "project", LEFT_OVER)
    code, out, err = run(root, "node", "scripts/check-leftovers.mjs")
    assert code == 1, out + err
    return err.splitlines()


@pytest.mark.parametrize(
    "message",
    [
        f'{PARCELS}: no other file uses "MOST_GRAMS": take its export away',
        f'{PARCELS}: nothing uses "gramsOf": delete it',
        f'{PARCELS}: nothing uses "OldRejection": delete it',
        f'{PARCELS}: only a test uses "boxesFor": delete both',
        f'{PARCELS}: "isBig" does the same as "isLarge" in crate.rule.ts: keep one of them, in the file of the thing that it asks about',
        f"{ORDERING}/application/weigh.step.ts: only post.use-case.ts uses this step: write it there",
    ],
)
def test_what_nobody_needs_is_reported(left_over, message):
    assert message in left_over


def test_nothing_that_is_needed_is_reported(left_over):
    """Neither a type of the own file, nor the same text about another kind of thing or with another limit, nor a step of two use cases, nor a module that has no door yet."""
    assert len(left_over) == 6, left_over


# --- Types, and the whole check


RIGHT_ROUTE = """{
    route: "POST /sales/:saleId/seat",
    takes: { buyerId: fromSignIn, saleId: fromPath, seat: fromBody(number), note: fromBody(optional(text)) },
    refuses: { "seat-is-taken": 409, "sale-is-unknown": 404 },
  }"""
# What is changed in the right route, and what the compiler has to name.
WRONG_ROUTES = {
    "refusal without a status": (', "sale-is-unknown": 404', "", "sale-is-unknown"),
    "status without a refusal": ('404 }', '404, "show-is-closed": 409 }', "show-is-closed"),
    "field that is missing": (", seat: fromBody(number)", "", "seat"),
    "optional field that is missing": (", note: fromBody(optional(text))", "", "note"),
    "field that the function does not take": ("saleId: fromPath,", "saleId: fromPath, price: fromBody(number),", "price"),
    "field of the wrong type": ("fromBody(number)", "fromBody(text)", "Reader<number>"),
    "function that can refuse, with nothing": ('{ "seat-is-taken": 409, "sale-is-unknown": 404 }', '"nothing"', "sale-is-unknown"),
    "optional field read as if it were always there": ("fromBody(optional(text))", "fromBody(text)", "SourceFor<string | undefined>"),
    "number from the path": ("seat: fromBody(number)", "seat: fromPath", "Reader<number>"),
    "function that needs a request, with nothing": (RIGHT_ROUTE.splitlines()[2].strip(), 'takes: "nothing",', "SourcesOf<"),
    "method that does not exist": ("POST", "BUY", "BUY /sales"),
}


@pytest.fixture(scope="module")
def compiled_routes(tmp_path_factory):
    door = f"{ORDERING}/presentation/http/moves.http.ts"
    head = 'import { fromBody, fromPath, fromSignIn, number, optional, text, type RoutesOf } from "#shared/http";\nimport type { Moves } from "./moves.http";\n\n'
    module = """import type { Result } from "#shared/result";

export type Moves = {
  moveSeat(request: { readonly buyerId: string; readonly saleId: string; readonly seat: number; readonly note?: string }): Promise<Result<string, "seat-is-taken" | "sale-is-unknown">>;
};
"""
    table = lambda route, name="moveSeat": f"{head}export const routes = {{\n  {name}: {route},\n}} satisfies RoutesOf<Moves>;\n"
    files = {f"{ORDERING}/presentation/http/right.http.ts": table(RIGHT_ROUTE), f"{ORDERING}/presentation/http/unknown.http.ts": table(RIGHT_ROUTE, "sellSeat")}
    for number, (old, new, _) in enumerate(WRONG_ROUTES.values()):
        assert old in RIGHT_ROUTE
        files[f"{ORDERING}/presentation/http/wrong-{number}.http.ts"] = table(RIGHT_ROUTE.replace(old, new, 1))
    root = make_project(tmp_path_factory.mktemp("routes") / "project", {door: module} | files)
    _, out, _ = run(root, "node_modules/.bin/tsc", "--noEmit", "--pretty", "false")
    return out


def errors_of(out, name):
    return "\n".join(line for line in out.splitlines() if f"/http/{name}.http.ts(" in line)


@pytest.mark.parametrize("mistake", WRONG_ROUTES)
def test_a_wrong_route_does_not_compile(compiled_routes, mistake):
    errors = errors_of(compiled_routes, f"wrong-{list(WRONG_ROUTES).index(mistake)}")
    assert WRONG_ROUTES[mistake][2] in errors, compiled_routes


def test_a_right_route_compiles_and_one_for_an_unknown_function_does_not(compiled_routes):
    assert errors_of(compiled_routes, "right") == "" and "sellSeat" in errors_of(compiled_routes, "unknown"), compiled_routes


# The type of a function in a module's door, and which rows for it are right.
SHAPES = {
    "() => Promise<readonly string[]>": {'takes: "nothing", refuses: "nothing"': True, 'takes: {}, refuses: "nothing"': False, 'takes: "nothing", refuses: {}': False},
    "() => Promise<Result<string, never>>": {'takes: "nothing", refuses: {}': True, 'takes: "nothing", refuses: "nothing"': False},
    '() => Promise<Result<string, "a"> | undefined>': {'takes: "nothing", refuses: { a: 409 }': True, 'takes: "nothing", refuses: "nothing"': False},
    '() => Result<string, "a">': {'takes: "nothing", refuses: "nothing"': False},
    '(request: { readonly id: string }) => Promise<Result<void, "a"> | Result<string, "b">>': {"takes: { id: fromPath }, refuses: { a: 404, b: 409 }": True, "takes: { id: fromPath }, refuses: { a: 404 }": False},
    "(id: string) => Promise<string>": {'takes: "nothing", refuses: "nothing"': False},
    "(one: { readonly id: string }, two: { readonly id: string }) => Promise<string>": {'takes: "nothing", refuses: "nothing"': False},
    "(request?: { readonly page?: number }) => Promise<string>": {'takes: { page: fromQuery(optional(number)) }, refuses: "nothing"': True, 'takes: "nothing", refuses: "nothing"': False},
    "(request: { readonly lines: readonly { readonly id: string; readonly note?: string }[] }) => Promise<string>": {
        'takes: { lines: fromBody(listOf(fields({ id: text, note: optional(text) }))) }, refuses: "nothing"': True,
        'takes: { lines: fromBody(listOf(fields({ id: text }))) }, refuses: "nothing"': False,
        'takes: { lines: fromBody(listOf(fields({ id: text, note: text }))) }, refuses: "nothing"': False,
    },
    '(request: { readonly showId: Identifier<"Show">; readonly friendId?: Identifier<"Buyer">; readonly buyerIds: readonly Identifier<"Buyer">[] }) => Promise<string>': {
        'takes: { showId: fromPath, friendId: fromBody(optional(text)), buyerIds: fromBody(listOf(text)) }, refuses: "nothing"': True,
        'takes: { showId: fromBody(text), friendId: fromBody(optional(text)), buyerIds: fromBody(listOf(text)) }, refuses: "nothing"': True,
        'takes: { showId: fromBody(number), friendId: fromBody(optional(text)), buyerIds: fromBody(listOf(text)) }, refuses: "nothing"': False,
        'takes: { showId: fromPath, friendId: fromBody(text), buyerIds: fromBody(listOf(text)) }, refuses: "nothing"': False,
    },
    "(request: { readonly limit: number | null; readonly most?: number | null }) => Promise<string>": {
        'takes: { limit: fromBody(orNone(number)), most: fromBody(optional(orNone(number))) }, refuses: "nothing"': True,
        'takes: { limit: fromBody(orNone(number)), most: fromBody(orNone(number)) }, refuses: "nothing"': False,
    },
}


def test_the_compiler_accepts_right_rows_and_refuses_wrong_ones_for_every_shape_of_a_function(tmp_path):
    head = 'import { fields, fromBody, fromPath, fromQuery, listOf, number, optional, orNone, text, type RoutesOf } from "#shared/http";\nimport type { Identifier } from "#shared/identifier";\nimport type { Result } from "#shared/result";\n\nexport const used: readonly unknown[] = [fields, fromBody, fromPath, fromQuery, listOf, number, optional, orNone, text];\nexport type Used = Result<string, string>;\n'
    rows = [(shape, row, is_right) for shape, of_the_shape in SHAPES.items() for row, is_right in of_the_shape.items()]
    files = {
        f"{ORDERING}/presentation/http/shape-{number}.http.ts": f'{head}type Door = {{ readonly ask: {shape} }};\nexport const routes = {{ ask: {{ route: "POST /a/:id", openTo: "everyone", {row} }} }} satisfies RoutesOf<Door>;\n'
        for number, (shape, row, _) in enumerate(rows)
    }
    _, out, _ = run(make_project(tmp_path / "project", files), "node_modules/.bin/tsc", "--noEmit", "--pretty", "false")
    judged = [(shape, row, errors_of(out, f"shape-{number}") == "") for number, (shape, row, _) in enumerate(rows)]
    assert judged == rows, out


def test_an_identifier_takes_any_text_but_not_the_identifier_of_another_kind(tmp_path):
    ids = f"{ORDERING}/domain/ids.entity.ts"
    lines = [
        'import type { Identifier } from "#shared/identifier";',
        'type ShowId = Identifier<"Show">;',
        'type BuyerId = Identifier<"Buyer">;',
        "declare const buyerId: BuyerId;",
        'export const right: readonly ShowId[] = ["opera", String(7)];',
        "export const asText: string = buyerId;",
        "export const isSame = (showId: ShowId): boolean => showId === String(7);",
        "export const otherKind: ShowId = buyerId;",
        "export const number: ShowId = 7;",
        "export const inARequest: { readonly showId: ShowId } = { showId: buyerId };",
    ]
    _, out, err = run(make_project(tmp_path / "project", {ids: "\n".join(lines) + "\n"}), "node_modules/.bin/tsc", "--noEmit", "--pretty", "false")
    assert re.findall(r"^(\S+?)\((\d+),", out, re.MULTILINE) == [(ids, "8"), (ids, "9"), (ids, "10")], out + err


def test_a_forgotten_kind_of_event_and_a_listener_that_can_refuse_do_not_compile(tmp_path):
    events = "src/hosts/events.modules.ts"
    lines = [
        'import type { ListenersOf } from "#shared/events";',
        'type Placed = { readonly name: "order-placed"; readonly orderId: string };',
        'type Cancelled = { readonly name: "order-cancelled"; readonly reason: string };',
        "const placed = async (event: Placed): Promise<void> => console.log(event.orderId);",
        "const cancelled = async (event: Cancelled): Promise<void> => console.log(event.reason);",
        "export const complete: ListenersOf<Placed | Cancelled> = {",
        '  "order-placed": [placed, placed], "order-cancelled": [] };',
        "export const forgotten: ListenersOf<Placed | Cancelled> = {",
        '  "order-placed": [placed] };',
        "export const mixedUp: ListenersOf<Placed | Cancelled> = {",
        '  "order-placed": [cancelled], "order-cancelled": [cancelled] };',
        "export const refusing: ListenersOf<Placed | Cancelled> = {",
        '  "order-placed": [async () => reject("is-full")], "order-cancelled": [] };',
        'import { reject } from "#shared/result";',
    ]
    root = make_project(tmp_path / "project", {events: "\n".join(lines) + "\n"})
    _, out, err = run(root, "node_modules/.bin/tsc", "--noEmit", "--pretty", "false")
    assert re.findall(r"^(\S+?)\((\d+),", out, re.MULTILINE) == [(events, "8"), (events, "11"), (events, "13")], out + err


def test_the_domain_example_compiles_and_the_mistakes_it_prevents_do_not(tmp_path):
    assert {Path(file).name for file in DOMAIN_EXAMPLE} == {
        "seat-count.value.ts", "guest-list.value.ts", "calendar-day.value.ts", "reservation.entity.ts", "seats-held.rule.ts", "reservation-paid.rule.ts",
        "reservation.examples.ts", "reservation-paid.rule.spec.ts"}
    mistakes = f"{ORDERING}/domain/mistakes.rule.ts"
    lines = [
        'import type { HeldReservation, Reservation } from "./reservation.entity";',
        'import type { SeatCount } from "./seat-count.value";',
        "",
        "export const unchecked: SeatCount = 2;",
        'export const unpaid = (held: HeldReservation): Reservation => ({ ...held, status: "paid" });',
    ]
    root = make_project(tmp_path / "project", DOMAIN_EXAMPLE | {mistakes: "\n".join(lines) + "\n"})
    _, out, err = run(root, "node_modules/.bin/tsc", "--noEmit", "--pretty", "false")
    assert re.findall(r"^(\S+?)\((\d+),", out, re.MULTILINE) == [(mistakes, "4"), (mistakes, "5")], out + err


def test_the_domain_example_does_what_the_skill_says(tmp_path):
    spec = f"{ORDERING}/domain/example.spec.ts"
    text = (Path(__file__).parent / "domain-example.spec.ts").read_text(encoding="utf-8")
    code, out, err = run(make_project(tmp_path / "project", DOMAIN_EXAMPLE | {spec: text}), "node_modules/.bin/vitest", "run", spec, f"{ORDERING}/domain/reservation-paid.rule.spec.ts")
    assert code == 0 and "2 passed (2)" in out, out + err


def test_the_application_example_passes_the_check_and_survives_clashes_and_breakdowns(tmp_path):
    modules = json.loads((SAMPLE / MODULE_MAP).read_text(encoding="utf-8")) | {"tickets": []}
    spec = (Path(__file__).parent / "application-example.spec.ts").read_text(encoding="utf-8")
    files = {MODULE_MAP: json.dumps(modules), f"{TICKETS}/tickets.public-api.spec.ts": spec}
    code, out, err = run(make_project(tmp_path / "project", APPLICATION_EXAMPLE | REST_OF_THE_APPLICATION_EXAMPLE | files), "pnpm", "run", "--silent", "check")
    assert code == 0, out + err


def test_the_lines_on_two_modules_compile_and_keep_the_rules(tmp_path):
    modules = json.loads((SAMPLE / MODULE_MAP).read_text(encoding="utf-8")) | {"tickets": []}
    root = make_project(tmp_path / "project", APPLICATION_EXAMPLE | REST_OF_THE_APPLICATION_EXAMPLE | two_modules_one_change() | {MODULE_MAP: json.dumps(modules)})
    for command in (["tsc", "--noEmit"], ["depcruise", "src", "--config", ".dependency-cruiser.cjs"], ["eslint", f"{TICKETS}/application"]):
        code, out, err = run(root, f"node_modules/.bin/{command[0]}", *command[1:])
        assert code == 0, out + err


def test_the_tests_of_a_skill_installed_in_the_project_do_not_run(tmp_path):
    root = make_project(tmp_path / "project", {".claude/skills/other/broken.spec.ts": 'import "./nothing";\n'})
    code, out, err = run(root, "pnpm", "run", "--silent", "test")
    assert code == 0 and "short-names.spec.ts" in run(root, "node_modules/.bin/vitest", "list", "--filesOnly")[1], out + err


@pytest.mark.parametrize(("make", "said_by_a_stack"), [(make_empty_project, ""), (make_project, "web-was-checked")], ids=["empty project", "sample project"])
def test_the_whole_check_passes(tmp_path, make, said_by_a_stack):
    code, out, err = run(make(tmp_path / "project"), "pnpm", "run", "--silent", "check")
    assert code == 0 and said_by_a_stack in out, out + err


# --- The contract


def test_the_contract_lists_the_kinds_that_the_sample_uses():
    table = (TEMPLATE / "contract.md").read_text(encoding="utf-8").partition("## File kinds")[2].partition("\n## ")[0]
    in_contract = set(re.findall(r"`\.([a-z-]+)`", table)) - {"spec", "tsx"}
    of_the_made_up_stack = {"web", "pages"}
    files = [path for path in (SAMPLE / "src").rglob("*.ts") if not of_the_made_up_stack & set(path.parts)]
    names = [path.name.removesuffix(".ts").removesuffix(".spec") for path in files]
    assert {name.partition(".")[2] for name in names if "." in name} == in_contract
