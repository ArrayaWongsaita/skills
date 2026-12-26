// node scripts/plant-faults.mjs [<commit>]: plants one fault after another and names those that no test notices. With a commit, only in the lines that changed since then.
// The files stay as they are: a fault goes into the code on its way to the tests.
import { execFileSync } from "node:child_process";
import { readFileSync, readdirSync } from "node:fs";
import { relative, resolve } from "node:path";
import { Writable } from "node:stream";
import ts from "typescript";
import { startVitest } from "vitest/node";

const PLANTED = /\/(domain|application)\/.*\.ts$|\/infrastructure\/.*\.adapter\.ts$/;
const NOT_PLANTED = /\.(spec|examples|ports|view)\.ts$/;
const MOVED = { "<": "<=", "<=": "<", ">": ">=", ">=": ">" };
const PARTS_OF_A_QUERY = ["where", "orderBy"];
const AT_ONCE = 3;

const [since] = process.argv.slice(2);

function stop(message) {
  console.error(message);
  process.exit(1);
}

function git(...words) {
  try {
    return execFileSync("git", words, { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] });
  } catch {
    return stop(`git does not know "${since}"`);
  }
}

function changedLines(file) {
  if (since === undefined || git("ls-files", "--others", "--", file) !== "") return () => true;
  const changes = [...git("diff", "-U0", since, "--", file).matchAll(/^@@ \S+ \+(\d+)(?:,(\d+))? @@/gm)];
  return (line) => changes.some(([, first, count = "1"]) => line >= Number(first) && line < Number(first) + Number(count));
}

function faultsIn(file) {
  const text = readFileSync(file, "utf8");
  const source = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true);
  const hasChanged = changedLines(file);
  const faults = [];
  const inOneLine = (from, to) => text.slice(from, to).replace(/\s+/g, " ").trim();
  const plant = (from, to, instead, what) => {
    const line = source.getLineAndCharacterOfPosition(from).line + 1;
    if (hasChanged(line)) faults.push({ file, text: text.slice(0, from) + instead + text.slice(to), told: `${file}:${line} ${what}` });
  };

  const visit = (node) => {
    const [from, to] = [node.getStart(), node.end];
    if (ts.isIfStatement(node) && /\breject\(/.test(node.thenStatement.getText())) plant(from, to, "", `without \`${inOneLine(from, to)}\``);
    if (ts.isBinaryExpression(node) && MOVED[node.operatorToken.getText()]) {
      const moved = MOVED[node.operatorToken.getText()];
      plant(node.operatorToken.getStart(), node.operatorToken.end, moved, `with ${moved} in \`${inOneLine(from, to)}\``);
    }
    if (ts.isNumericLiteral(node) && Number(node.text) > 1) plant(from, to, String(Number(node.text) + 1), `with ${Number(node.text) + 1} in place of ${node.getText()}`);
    if (ts.isPropertyAssignment(node) && ts.isArrayLiteralExpression(node.initializer) && node.initializer.elements.length > 0) {
      plant(node.initializer.getStart(), to, "[]", `with an empty list in \`${inOneLine(from, to)}\``);
    }
    if (ts.isCallExpression(node) && ts.isPropertyAccessExpression(node.expression) && PARTS_OF_A_QUERY.includes(node.expression.name.text)) {
      const rest = node.expression.expression.end;
      plant(rest, to, "", `without \`${inOneLine(rest, to)}\``);
    }
    ts.forEachChild(node, visit);
  };
  visit(source);
  return faults;
}

const nowhere = () => new Writable({ write: (_text, _encoding, done) => done() });

/** The test files that do not pass, among those that use one of `files`. */
async function failingTests(files, { plugins = [], bail = 0 } = {}) {
  const options = { watch: false, related: files.map((file) => resolve(file)), passWithNoTests: true, reporters: [{}], fsModuleCache: false, bail };
  const vitest = await startVitest("test", [], options, { plugins }, { stdout: nowhere(), stderr: nowhere() });
  const failing = vitest.state.getTestModules().filter((module) => !["passed", "skipped"].includes(module.state())).map((module) => relative(".", module.moduleId));
  if (vitest.state.getUnhandledErrors().length > 0) failing.push("an error outside of the tests");
  await vitest.close();
  return failing;
}

async function isNoticed({ file, text }) {
  const plugin = { name: "planted-fault", enforce: "pre", load: (id) => (id === resolve(file) ? text : undefined) };
  return (await failingTests([file], { plugins: [plugin], bail: 1 })).length > 0;
}

if (since !== undefined) git("rev-parse", "--verify", `${since}^{commit}`);
const files = readdirSync("src", { recursive: true }).map((name) => `src/${name}`).filter((file) => PLANTED.test(file) && !NOT_PLANTED.test(file)).sort();
const faults = files.flatMap(faultsIn);
if (faults.length === 0) {
  console.log("No line changed that a fault can be planted in");
  process.exit(0);
}

const failing = await failingTests([...new Set(faults.map(({ file }) => file))]);
if (failing.length > 0) stop(`These tests fail before any fault is planted: ${failing.join(", ")}`);

console.log(`Planting ${faults.length} faults, one after another`);
const waiting = [...faults];
await Promise.all(Array.from({ length: AT_ONCE }, async () => {
  for (let fault = waiting.shift(); fault; fault = waiting.shift()) fault.isNoticed = await isNoticed(fault);
}));
const unnoticed = faults.filter((fault) => !fault.isNoticed);
for (const { told } of unnoticed) console.log(told);
console.log(
  unnoticed.length === 0
    ? "The tests notice every one"
    : `No test notices these ${unnoticed.length} of ${faults.length}. For each one add the row or the case that shows it, or take the line out when nothing needs it.`,
);
process.exit(0);
