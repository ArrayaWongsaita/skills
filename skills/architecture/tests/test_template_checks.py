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
    f"{ORDERING}/domain/refund.ts": "end the name with .entity.ts or .value.ts or .rule.ts or .events.ts",
    f"{ORDERING}/domain/price.adapter.ts": "end the name with .entity.ts",
    f"{ORDERING}/domain/order.entity.tsx": "end the name with .entity.ts",
    f"{ORDERING}/application/notes.md": "end the name with .use-case.ts",
    f"{ORDERING}/domain/rules/refund.rule.ts": "no file belongs in this folder",
    f"{ORDERING}/composition/ordering.composition.ts": "no file belongs in this folder",
    "src/main.ts": "no file belongs in this folder",
    f"{ORDERING}/infrastructure/mongo/orders.adapter.ts": "registers itself in architecture/stacks/",
    f"{ORDERING}/presentation/fastify/ordering.routes.ts": "registers itself in architecture/stacks/",
    f"{ORDERING}/presentation/web/helpers.ts": "end the name with .routes.ts or .page.ts",
    "src/pages/orders/order-list.tsx": "code files in src/pages/ are named page, layout",
    "src/shared/helpers.ts": "end the name with .value.ts",
    "src/shared/fastify-responses.ts": "end the name with .value.ts",
}
LEFT_BY_THE_FINDER = ["src/.DS_Store", f"{ORDERING}/.DS_Store"]


@pytest.fixture(scope="session")
def misplaced(tmp_path_factory):
    root = make_project(tmp_path_factory.mktemp("names") / "project", dict.fromkeys([*NAMES, *LEFT_BY_THE_FINDER], "\n"))
    code, out, err = run(root, "node", "scripts/check-file-names.mjs")
    assert code == 1, out + err
    return dict(line.split(": ", 1) for line in err.splitlines())


@pytest.mark.parametrize("file", NAMES)
def test_a_misplaced_file_is_reported(misplaced, file):
    assert NAMES[file] in misplaced[file]


def test_no_other_file_is_reported(misplaced):
    assert set(misplaced) == set(NAMES)


# --- What the project declares about itself: files -> part of the message

MODULE_MAP = "src/modules/module-map.json"
WEB = "architecture/stacks/web.json"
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
}


@pytest.mark.parametrize("fault", DECLARATIONS)
def test_a_wrong_declaration_stops_the_check_and_names_the_file(tmp_path, fault):
    files, expected = DECLARATIONS[fault]
    code, out, err = run(make_project(tmp_path / "project", files), "node", "scripts/check-file-names.mjs")
    assert code == 1 and expected in err, out + err
    assert "    at " not in err, "a stack trace hides the message"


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
    "domain uses a port": (
        f"{ORDERING}/domain/e.rule.ts", USES_TYPE.format("Orders", "../application/ordering.ports"), "domain-knows-only-domain"),
    "use case uses an adapter": (
        f"{ORDERING}/application/a.use-case.ts", USES.format("inMemoryOrders", "../infrastructure/in-memory/orders.adapter"),
        "application-knows-only-domain-and-ports"),
    "use case uses a package": (
        f"{ORDERING}/application/b.use-case.ts", USES.format("vi", "vitest"), "application-knows-only-domain-and-ports"),
    "use case calls a use case": (
        f"{ORDERING}/application/c.use-case.ts", USES.format("buyProduct", "./buy-product.use-case"), "use-cases-do-not-call-each-other"),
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
        f"{ORDERING}/infrastructure/in-memory/a.adapter.ts", USES.format("orderingStatuses", "../../presentation/http/ordering.http"),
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
    "route uses the database package": (
        f"{ORDERING}/presentation/web/c.routes.ts", USES.format("DatabaseSync", "node:sqlite"), "filedb-packages-stay-in-its-folders"),
    "page builds a module": (
        "src/pages/a/page.ts", USES.format("createOrdering", "#modules/ordering/ordering.public-api"), "web-folders-only-connect"),
    "page uses an adapter": (
        "src/pages/b/page.ts", USES.format("inMemoryOrders", "#modules/ordering/infrastructure/in-memory/orders.adapter"),
        "web-folders-only-connect"),
}
SECOND_FILE_OF_THE_CIRCLE = f"{ORDERING}/domain/g.rule.ts"
ALLOWED_IMPORTS = {
    "src/modules/catalog/domain/price.entity.ts": "export type Price = { readonly cents: number };\n",
    f"{ORDERING}/domain/probe.rule.spec.ts": """import { randomUUID } from "node:crypto";
import { inMemoryOrders } from "../infrastructure/in-memory/orders.adapter";

export const used = [randomUUID, inMemoryOrders];
""",
    f"{ORDERING}/presentation/web/signature.routes.ts": """import "a-package-that-is-not-installed";
import { createHmac } from "node:crypto";

export const used = createHmac;
""",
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
    assert [rule["name"] for rule in import_rules(imports[0]) if not rule.get("comment")] == []


def test_the_import_checker_reads_the_same_declarations(tmp_path):
    files, expected = DECLARATIONS["module missing from the map"]
    code, out, err = run(make_project(tmp_path / "project", files), "pnpm", "run", "--silent", "arch")
    assert code != 0 and expected in out + err


# --- Types, and the whole check


def test_a_refusal_without_a_status_does_not_compile(tmp_path):
    root = make_project(tmp_path / "project")
    statuses = root / f"{ORDERING}/presentation/http/ordering.http.ts"
    text = statuses.read_text(encoding="utf-8")
    assert '  "product-not-found": 404,\n' in text
    statuses.write_text(text.replace('  "product-not-found": 404,\n', ""), encoding="utf-8")
    code, out, err = run(root, "node_modules/.bin/tsc", "--noEmit")
    assert code != 0 and "product-not-found" in out, out + err


@pytest.mark.parametrize("make", [make_empty_project], ids=["empty project"])
def test_the_whole_check_passes(tmp_path, make):
    code, out, err = run(make(tmp_path / "project"), "pnpm", "run", "--silent", "check")
    assert code == 0, out + err
