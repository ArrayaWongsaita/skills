// Written by the vitest-unit skill. Plants one fault after another in the changed lines and names those that no unit test notices.
//
//   unit-faults.mjs [--since <ref>] [--max 60] [--seconds 30]
//
// The files stay as they are: a fault goes into the code on its way to the tests. Each has a process of its own, which is
// stopped after --seconds, since a fault can make a loop endless; that counts as noticed. Needs typescript in the project.
// Ends with 0 when it could plant, whatever it found, and with 2 when it could not.
import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { availableParallelism, tmpdir } from "node:os";
import { join, relative, resolve } from "node:path";
import { changedFiles, end, git, isCode, isTest, nowhere, reachOf, readArguments, startOf, Stop } from "./unit-files.mjs";

const SWAPPED = { "<": "<=", "<=": "<", ">": ">=", ">=": ">", "&&": "||", "||": "&&", "===": "!==", "!==": "===", "==": "!=", "!=": "==", "+": "-", "-": "+" };

/** Which lines of a file changed since `start`. */
function changedLines(file, start) {
  if (git("ls-files", "--others", "--", file)) return () => true;
  const changes = [...git("diff", "-U0", start, "--", file).matchAll(/^@@ \S+ \+(\d+)(?:,(\d+))? @@/gm)];
  return (line) => changes.some(([, first, count = "1"]) => line >= Number(first) && line < Number(first) + Number(count));
}

function faultsIn(file, start, ts) {
  const text = readFileSync(file, "utf8"), source = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true);
  const hasChanged = changedLines(file, start), faults = [];
  const short = (node) => {
    const words = node.getText().replace(/\s+/g, " ");
    return `\`${words.length > 60 ? `${words.slice(0, 57)}...` : words}\``;
  };
  const plant = (from, to, instead, what) => {
    const line = source.getLineAndCharacterOfPosition(from).line + 1;
    if (hasChanged(line)) faults.push({ file, text: text.slice(0, from) + instead + text.slice(to), told: `${file}:${line} ${what}` });
  };
  const joinsText = (node) => ts.isStringLiteralLike(node) || ts.isTemplateExpression(node)
    || (ts.isBinaryExpression(node) && (joinsText(node.left) || joinsText(node.right)));
  const visit = (node) => {
    if (ts.isTypeNode(node) || ts.isEnumMember(node)) return;
    if (ts.isIfStatement(node)) {
      const { expression } = node;
      plant(expression.getStart(), expression.end, "false", `never takes \`if\` ${short(expression)}`);
      plant(expression.getStart(), expression.end, "true", `always takes \`if\` ${short(expression)}`);
    }
    if (ts.isThrowStatement(node)) plant(node.getStart(), node.end, ";", `without ${short(node)}`);
    if (ts.isBinaryExpression(node)) {
      const sign = node.operatorToken, other = SWAPPED[sign.getText()];
      if (other && !(sign.getText() === "+" && joinsText(node))) plant(sign.getStart(), sign.end, other, `with ${other} in ${short(node)}`);
    }
    if (ts.isNumericLiteral(node)) plant(node.getStart(), node.end, String(Number(node.text) + 1), `with ${Number(node.text) + 1} in place of ${node.getText()}`);
    ts.forEachChild(node, visit);
  };
  visit(source);
  return faults;
}

/** In a process of its own: runs the tests that use `files`, with the fault when there is one, and writes down what came out. */
async function runOne(path) {
  const { files, fault, answer } = JSON.parse(readFileSync(path, "utf8"));
  const { createVitest } = await import("vitest/node");
  let isPlanted = false;
  const options = { watch: false, related: files.map((file) => resolve(file)), passWithNoTests: true, reporters: [{}], bail: fault ? 1 : 0,
                    fsModuleCache: false, coverage: { enabled: false } };
  const vitest = await createVitest("test", options, {}, { stdout: nowhere(), stderr: nowhere() });
  // Where the code is loaded, and not as a plugin: before Vitest 5, the projects of a configuration do not take one over.
  const places = fault ? new Set(vitest.projects.flatMap((project) => Object.values(project.vite.environments))) : [];
  for (const { pluginContainer } of places) {
    const load = pluginContainer.load.bind(pluginContainer);
    pluginContainer.load = async (id, ...more) => {
      if (id.split("?")[0] !== resolve(fault.file).replaceAll("\\", "/")) return load(id, ...more);
      isPlanted = true;
      return { code: fault.text };
    };
  }
  await vitest.start();
  const failing = vitest.state.getTestModules().filter((module) => !["passed", "skipped"].includes(module.state())).map((module) => relative(".", module.moduleId));
  if (vitest.state.getUnhandledErrors().length) failing.push("an error outside of the tests");
  writeFileSync(answer, JSON.stringify({ isPlanted, failing }));
  process.exit(0);
}

/** What `runOne` found, or null when it had to be stopped. */
function ask(folder, number, task, seconds) {
  const path = join(folder, `${number}.json`), answer = join(folder, `${number}.answer.json`);
  writeFileSync(path, JSON.stringify({ ...task, answer }));
  return new Promise((done, fail) => {
    const child = spawn(process.execPath, [import.meta.filename, "--one", path], { stdio: ["ignore", "ignore", "pipe"], detached: process.platform !== "win32" });
    let errors = "", isLate = false;
    child.stderr.on("data", (text) => (errors += text));
    const timer = setTimeout(() => {
      isLate = true;
      stopTree(child);
    }, seconds * 1000);
    running.add(child);
    child.on("exit", () => {
      clearTimeout(timer);
      running.delete(child);
      if (isLate) done(null);
      else if (existsSync(answer)) done(JSON.parse(readFileSync(answer, "utf8")));
      else fail(new Stop(`Vitest did not run:\n${errors.trim()}`));
    });
  });
}

const running = new Set();
/** A process and the workers it started: a worker in an endless loop does not end with it. */
function stopTree(child) {
  try {
    if (process.platform === "win32") spawn("taskkill", ["/pid", String(child.pid), "/t", "/f"]);
    else process.kill(-child.pid, "SIGKILL");
  } catch {
    // It has ended by itself.
  }
}
for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => {
    running.forEach(stopTree);
    process.exit(130);
  });
}

async function main() {
  const given = readArguments(["--since", "--max", "--seconds"]);
  const [max, seconds] = [given.max ?? 60, given.seconds ?? 30].map(Number);
  if (!(max > 0 && seconds > 0)) throw new Stop("--max and --seconds take a number above 0");
  const { default: ts } = await import("typescript").catch(() => {
    throw new Stop("typescript is not installed in this project, and planting faults needs it");
  });
  const start = startOf(given.since);
  const code = changedFiles(start, given.since).filter((path) => existsSync(path) && isCode(path) && !isTest(path));
  const { reach } = await reachOf(code, start);
  const withFaults = code.map((file) => ({ file, faults: faultsIn(file, start, ts) })).filter(({ faults }) => faults.length);
  for (const { file } of withFaults.filter(({ file }) => !reach.get(file))) console.log(`${file}: no test reaches this file, so no fault was planted`);
  const all = withFaults.filter(({ file }) => reach.get(file)).flatMap(({ faults }) => faults);
  if (!all.length) {
    console.log("No fault was planted: no changed line that a test reaches has something to break");
    return 0;
  }
  // From every file in turn, so that a limit does not leave out the last files.
  const faults = all.length > max ? all.filter((_, index) => Math.floor((index * max) / all.length) !== Math.floor(((index - 1) * max) / all.length)) : all;
  const folder = mkdtempSync(join(tmpdir(), "unit-faults-"));
  try {
    const before = await ask(folder, "before", { files: [...new Set(faults.map(({ file }) => file))] }, seconds * 4);
    if (!before) throw new Stop(`The tests take longer than ${seconds * 4} seconds without any fault. Give more --seconds`);
    if (before.failing.length) throw new Stop(`These tests fail before any fault is planted:\n  ${before.failing.join("\n  ")}`);
    console.log(`Planting ${faults.length} faults, one after another${faults.length < all.length ? ` (${all.length - faults.length} are left out: --max ${all.length} plants all)` : ""}`);
    const waiting = [...faults.entries()], unnoticed = [], lost = [], late = [];
    await Promise.all(Array.from({ length: Math.min(4, Math.ceil(availableParallelism() / 2)) }, async () => {
      for (let next = waiting.shift(); next; next = waiting.shift()) {
        const [number, fault] = next, found = await ask(folder, number, { files: [fault.file], fault }, seconds);
        if (!found) late.push(number);
        else if (!found.isPlanted) lost.push(number);
        else if (!found.failing.length) unnoticed.push(number);
      }
    }));
    const told = (numbers) => numbers.sort((a, b) => a - b).map((number) => `  ${faults[number].told}`).join("\n");
    if (lost.length) {
      throw new Stop(`${lost.length} faults did not reach the tests, so this says nothing about them. The tests get their code `
        + `in a way of their own, such as a browser or \`server.deps.external\`:\n${told(lost)}`);
    }
    if (late.length) console.log(`Stopped after ${seconds} seconds, which counts as noticed:\n${told(late)}`);
    console.log(unnoticed.length ? `No test notices these ${unnoticed.length} of ${faults.length}:\n${told(unnoticed)}` : "The tests notice every one");
    return 0;
  } finally {
    running.forEach(stopTree);
    rmSync(folder, { recursive: true, force: true });
  }
}

if (process.argv[2] === "--one") await runOne(process.argv[3]);
else await end(main);
