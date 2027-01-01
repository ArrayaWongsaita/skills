"""Node takes the code of a project as its bundler does."""

import subprocess

from conftest import SKILL

BUNDLED = '{"compilerOptions": {"module": "esnext", "moduleResolution": "bundler"}}'


def shown(project, code, call, **files):
    (project / "tsconfig.json").write_text(BUNDLED)
    (project / "code.ts").write_text(code)
    (project / "sentences.ts").write_text(f'import {{ run }} from "./code";\nexport default [["One.", "run", () => {call}]];\n')
    done = subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.ts", "code.ts"], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert done.returncode == 0, done.stderr
    return done.stdout


def package(project, name, **files):
    folder = project / "node_modules" / name
    folder.mkdir()
    (folder / "package.json").write_text(f'{{"name": "{name}", "version": "1.0.0"}}')
    for file, text in files.items():
        (folder / file.replace("_js", ".js").replace("_d_ts", ".d.ts")).write_text(text)


def test_an_old_package_leaves_its_file_endings_to_the_bundler(project):
    """As `next/image` and `next/link` do. What was a default stands inside of `module.exports` there."""
    package(
        project, "old-kit", greet_js='module.exports = require("./inner");\n',
        inner_js='"use strict";\nObject.defineProperty(exports, "__esModule", { value: true });\nexports.default = (name) => `Hello ${name}`;\nexports.loud = (text) => text.toUpperCase();\n',
        greet_d_ts="export default function greet(name: string): string;\nexport declare function loud(text: string): string;\n",
    )
    code = 'import greet, { loud } from "old-kit/greet";\n\nexport const run = (name: string) => `${greet(name)}, ${loud(name)}`;\n'
    assert 'run("Ben") → Hello Ben, BEN\n' in shown(project, code, 'run("Ben")')


def test_a_package_that_is_its_own_default(project):
    package(project, "small-kit", index_js="module.exports = (name) => `Hello ${name}`;\n")
    code = 'import greet from "small-kit";\nimport { sep } from "node:path";\nimport path from "node:path";\n\nexport const run = (name: string) => [greet(name), path.sep === sep];\n'
    assert "run(\"Ben\") → [ 'Hello Ben', true ]\n" in shown(project, code, 'run("Ben")')


def test_a_package_that_is_not_there(project):
    (project / "code.ts").write_text('import greet from "no-kit/greet";\nexport const run = () => greet();\n')
    (project / "sentences.ts").write_text('import { run } from "./code.ts";\nexport default [["One.", "run", () => run()]];\n')
    done = subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.ts", "code.ts"], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert (done.returncode, done.stdout) == (2, "")
    assert "sentences.ts cannot run: Cannot find package 'no-kit'" in done.stderr


def test_a_mark_that_only_tells_the_bundler_where_code_may_run(project):
    package(project, "server-only", index_js='throw new Error("This module cannot be imported from a Client Component module.");\n')
    assert "run() → 3\n" in shown(project, 'import "server-only";\n\nexport const run = () => 3;\n', "run()")


def test_values_from_a_json_file(project):
    (project / "prices.json").write_text('{ "tea": 40 }')
    for how in ["", ' with { type: "json" }']:
        code = f'import prices from "./prices.json"{how};\n\nexport const run = () => prices.tea;\n'
        assert "run() → 40\n" in shown(project, code, "run()")
