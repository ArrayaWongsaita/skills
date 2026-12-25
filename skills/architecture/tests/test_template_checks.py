"""The template's checkers, run on the sample project: it passes, and each planted fault is reported for the right reason.

All faults of one tool are planted in one copy of the project, so each tool runs once.
"""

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
