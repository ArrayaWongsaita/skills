import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / "scripts"))

# Stands in for Playwright: answers `--list` from state.json and writes down what a run was given.
STAND_IN = r"""
const fs = require("node:fs"), path = require("node:path");
const args = process.argv.slice(2), here = (name) => path.join(__dirname, name);
const state = JSON.parse(fs.readFileSync(here("state.json"), "utf8"));
const value = (flag) => args.find((arg) => arg.startsWith(flag + "="))?.slice(flag.length + 1) ?? (args.includes(flag) ? args[args.indexOf(flag) + 1] : undefined);
if (args.includes("--list")) {
  const since = value("--only-changed");
  fs.appendFileSync(here("listings.jsonl"), JSON.stringify(args) + "\n");
  const suites = [];
  // Like Playwright: a line of the list is cut at every ›, and titles are compared as they are, without empty ones.
  const listed = value("--test-list") && fs.readFileSync(value("--test-list"), "utf8").split("\n").filter(Boolean).map((line) => line.split("›").map((part) => part.trim()).join("\0"));
  const titles = (test) => [...(test.project ? [`[${test.project}]`] : []), test.file, ...test.suites.filter(Boolean), test.title].join("\0");
  for (const test of state.tests) {
    if (since !== undefined && test.project !== "setup" && !state.onlyChanged.includes(test.file)) continue;
    if (listed && !listed.includes(titles(test))) continue;
    if (args.includes("--last-failed") && !state.lastFailed.includes(test.title)) continue;
    let suite = { title: test.file, file: test.file, specs: [], suites: [] };
    suites.push(suite);
    for (const title of test.suites) { const inner = { title, file: test.file, specs: [], suites: [] }; suite.suites.push(inner); suite = inner; }
    suite.specs.push({ title: test.title, file: test.file, line: 1, tags: test.tags, tests: [{ projectName: test.project }] });
  }
  const rootDir = path.join(process.cwd(), "e2e"), testDir = path.join(process.cwd(), state.testDir);
  const projects = [...new Set(state.tests.map((test) => test.project))].map((name) => ({ name, testDir }));
  console.log(JSON.stringify({ config: { rootDir, projects }, suites: state.errors.length ? [] : suites, errors: state.errors.map((message) => ({ message })) }));
  process.exit(state.errors.length ? 1 : 0);
}
const file = value("--test-list");
const list = fs.readFileSync(file, "utf8").split("\n").filter(Boolean);
fs.writeFileSync(here("ran.json"), JSON.stringify({ list, args, file }));
process.exit(fs.existsSync(here("exit-code")) ? Number(fs.readFileSync(here("exit-code"), "utf8")) : 0);
"""
AREAS = {"@cart": ["app/cart/**"], "@checkout": ["app/checkout/**"], "@main": ["lib/auth.ts"]}


class Project:
    """A made-up project in git with one commit, two pages and a stand-in for Playwright."""

    def __init__(self, repository: Path, folder: str = ""):
        self.repository, self.root = repository, repository / folder
        self.playwright = self.root / "node_modules/@playwright/test"
        self.write(".gitignore", "node_modules\n")
        self.write("package.json", '{\n  "name": "shop"\n}\n')
        for path in ("app/cart/page.tsx", "app/checkout/page.tsx", "lib/auth.ts", "e2e/cart.spec.ts", "e2e/flow.spec.ts", "e2e/login.setup.ts"):
            self.write(path, "export {}\n")
        self.write("node_modules/@playwright/test/package.json", '{"name": "@playwright/test", "exports": {"./cli": "./cli.js"}}')
        self.write("node_modules/@playwright/test/cli.js", STAND_IN)
        script = SKILL_DIR / "template/e2e-changed.mjs"
        if script.is_file():
            shutil.copy(script, self.root / "e2e")
        self.areas()
        self.state = {"tests": [], "onlyChanged": [], "errors": [], "lastFailed": [], "testDir": "e2e"}
        self.tests([{"file": "cart.spec.ts", "title": "adds", "tags": ["cart"]},
                    {"file": "flow.spec.ts", "title": "buys", "tags": ["cart", "checkout", "main"]},
                    {"file": "login.setup.ts", "title": "signs in", "tags": [], "project": "setup"}])
        self.git("init", "-q", "-b", "main")
        self.commit()

    def write(self, path: str, text: str = "changed\n") -> Path:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return target

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@example.invalid", *args], cwd=self.repository,
                              capture_output=True, text=True, encoding="utf-8", check=True).stdout

    def commit(self) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")

    def areas(self, **keys) -> None:
        self.write("e2e/areas.json", json.dumps({"areas": AREAS, "ignore": ["docs/**", "**/*.md"], "setupProjects": ["setup"], **keys}))

    def _save(self, **changes) -> None:
        self.state.update(changes)
        (self.playwright / "state.json").write_text(json.dumps(self.state), encoding="utf-8")

    def tests(self, tests: list[dict]) -> None:
        self._save(tests=[{"project": "chromium", "suites": [], **test} for test in tests])

    def only_changed(self, files: list[str]) -> None:
        self._save(onlyChanged=files)

    def last_failed(self, titles: list[str]) -> None:
        self._save(lastFailed=titles)

    def test_dir(self, folder: str) -> None:
        self._save(testDir=folder)

    def errors(self, messages: list[str]) -> None:
        self._save(errors=messages)

    def run(self, *args: str, cwd: str = ".") -> subprocess.CompletedProcess:
        folder = self.root / cwd
        return subprocess.run(["node", os.path.relpath(self.root / "e2e/e2e-changed.mjs", folder), *args], cwd=folder,
                              capture_output=True, text=True, encoding="utf-8")

    def ran(self) -> dict | None:
        path = self.playwright / "ran.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def listings(self) -> list[list[str]]:
        return [json.loads(line) for line in (self.playwright / "listings.jsonl").read_text(encoding="utf-8").splitlines()]


CART, FLOW = "[chromium] › cart.spec.ts › adds", "[chromium] › flow.spec.ts › buys"


@pytest.fixture
def project(tmp_path) -> Project:
    return Project(tmp_path / "shop")
