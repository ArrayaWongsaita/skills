// Written by the vitest-unit skill. Plants one fault after another in the changed lines and names those that no unit test notices.
//
//   unit-faults.mjs [--since <ref>] [--max 60] [--seconds 30] [--config <file>]
//
// The files stay as they are: a fault goes into the code on its way to the tests. Each has a process of its own, which is
// stopped after --seconds, since a fault can make a loop endless; that counts as noticed. Needs typescript in the project.
// Ends with 0 when it could plant, whatever it found, and with 2 when it could not.
import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { availableParallelism, tmpdir } from "node:os";
import { join, relative, resolve } from "node:path";
import { changedFiles, end, git, isCode, isTest, nowhere, PLAIN, readArguments, startOf, Stop, testsOf } from "./unit-files.mjs";

const IS_CONFIG = /(^|\/)[\w.-]+\.(config|workspace)\.[mc]?[jt]s$/;
const SWAPPED = { "<": "<=", "<=": "<", ">": ">=", ">=": ">", "&&": "||", "||": "&&", "===": "!==", "!==": "===", "==": "!=", "!=": "==", "+": "-", "-": "+" };

/** Which lines of a file changed since `start`. */
function changedLines(file, start) {
  if (git("ls-files", "--others", "--", file)) return () => true;
  const changes = [...git("diff", ...PLAIN, "-U0", start, "--", file).matchAll(/^@@ \S+ \+(\d+)(?:,(\d+))? @@/gm)];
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
    if (!hasChanged(line)) return;
    const changed = text.slice(0, from) + instead + text.slice(to);
    // Code that cannot be read would fail every test and count as noticed.
    const isCodeStill = !ts.transpileModule(changed, { fileName: file, reportDiagnostics: true }).diagnostics?.length;
    if (isCodeStill) faults.push({ file, text: changed, told: `${file}:${line} ${what}` });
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
      if (other && !(sign.getText() === "+" && joinsText(node))) plant(sign.getStart(), sign.end, ` ${other} `, `with ${other} in ${short(node)}`);
    }
    if (ts.isNumericLiteral(node) && node.parent.name !== node) plant(node.getStart(), node.end, `(${Number(node.text) + 1})`, `with ${Number(node.text) + 1} in place of ${node.getText()}`);
    ts.forEachChild(node, visit);
  };
  visit(source);
  return faults;
}

/** In a process of its own: runs the tests that use `files`, with the fault when there is one, and writes down what came out. */
async function runOne(path) {
  const { files, fault, answer, config } = JSON.parse(readFileSync(path, "utf8"));
  const parent = process.ppid;
  setInterval(() => process.ppid !== parent && process.platform !== "win32" && process.kill(-process.pid, "SIGKILL"), 500).unref();
  const { createVitest } = await import("vitest/node");
  // The planted code leaves this file when it runs. That it was loaded says little: Vitest also loads code to follow imports.
  const trace = `${answer}.ran`;
  const mark = `globalThis.process?.getBuiltinModule?.("node:fs").writeFileSync(${JSON.stringify(trace)}, "");`;
  const options = { watch: false, related: files.map((file) => resolve(file)), passWithNoTests: true, reporters: [{}], bail: fault ? 1 : 0,
                    fsModuleCache: false, coverage: { enabled: false }, ...(config && { config }) };
  const vitest = await createVitest("test", options, {}, { stdout: nowhere(), stderr: nowhere() });
  // Where the code is loaded, and not as a plugin: before Vitest 5, the projects of a configuration do not take one over.
  const places = fault ? new Set(vitest.projects.flatMap((project) => Object.values(project.vite.environments))) : [];
  for (const { pluginContainer } of places) {
    const load = pluginContainer.load.bind(pluginContainer);
    pluginContainer.load = async (id, ...more) => {
      if (id.split("?")[0] !== resolve(fault.file).replaceAll("\\", "/")) return load(id, ...more);
      return { code: fault.text.replace(/^\uFEFF?(#!.*\n)?/, (_all, first = "") => first + mark) };
    };
  }
  await vitest.start();
  const failing = vitest.state.getTestModules().filter((module) => !["passed", "skipped"].includes(module.state())).map((module) => relative(".", module.moduleId));
  if (vitest.state.getUnhandledErrors().length) failing.push("an error outside of the tests");
  writeFileSync(answer, JSON.stringify({ isPlanted: existsSync(trace), failing }));
  // Closing also takes down what a global setup of the project has started.
  await Promise.race([vitest.close(), new Promise((done) => setTimeout(done, 5000))]);
  process.exit(0);
}

/** What `runOne` found and how many seconds it took, or null when it had to be stopped. */
function ask(folder, number, task, seconds) {
  const path = join(folder, `${number}.json`), answer = join(folder, `${number}.answer.json`);
  writeFileSync(path, JSON.stringify({ ...task, answer }));
  const began = performance.now();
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
      if (existsSync(answer)) done({ ...JSON.parse(readFileSync(answer, "utf8")), seconds: (performance.now() - began) / 1000 });
      else if (isLate) done(null);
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

/** Does `work` with every task, `atOnce` at a time. */
async function sideBySide(tasks, atOnce, work) {
  const waiting = [...tasks.entries()];
  await Promise.all(Array.from({ length: atOnce }, async () => {
    for (let next = waiting.shift(); next; next = waiting.shift()) await work(next[1], next[0]);
  }));
}

/** Runs the tests without a fault, as they will run with one: they have to pass, also beside each other, and in good time. */
async function tryOut(folder, faults, seconds, config) {
  const files = [...new Set(faults.map(({ file }) => file))], patience = seconds * 4;
  let atOnce = Math.min(4, Math.ceil(availableParallelism() / 2)), slowest = 0;
  const copies = files.flatMap((file) => Array(Math.min(atOnce, faults.filter((fault) => fault.file === file).length)).fill(file));
  const failing = new Set();
  await sideBySide(copies, atOnce, async (file, number) => {
    const found = await ask(folder, `before-${number}`, { files: [file], config }, patience);
    if (!found) throw new Stop(`The tests of ${file} take longer than ${patience} seconds without any fault. Give more --seconds`);
    slowest = Math.max(slowest, found.seconds);
    if (found.failing.length) failing.add(file);
  });
  for (const file of failing) {
    const found = await ask(folder, "alone", { files: [file], config }, patience);
    if (!found || found.failing.length) throw new Stop(`These tests fail before any fault is planted:\n  ${found?.failing.join("\n  ") ?? file}`);
    slowest = Math.max(slowest, found.seconds);
  }
  if (failing.size) {
    console.log("These tests fail when they run side by side, so one fault is tried at a time");
    atOnce = 1;
  }
  return { atOnce, limit: Math.max(seconds, Math.ceil(slowest * 3)) };
}

async function main() {
  const given = readArguments(["--since", "--max", "--seconds", "--config"]);
  if (given.rest.length) throw new Stop(`nothing goes to Vitest from here: ${given.rest.join(" ")}`);
  const [max, seconds] = [given.max ?? 60, given.seconds ?? 30].map(Number);
  if (!(max > 0 && seconds > 0)) throw new Stop("--max and --seconds take a number above 0");
  const { default: ts } = await import("typescript").catch(() => {
    throw new Stop("typescript is not installed in this project, and planting faults needs it");
  });
  const start = startOf(given.since);
  const code = changedFiles(start, given.since).files.filter((path) => isCode(path) && !isTest(path) && !IS_CONFIG.test(path));
  const tests = await testsOf(code, given.config);
  const withFaults = code.filter((file) => !tests.get(file).includes(file)).map((file) => ({ file, faults: faultsIn(file, start, ts) })).filter(({ faults }) => faults.length);
  for (const { file } of withFaults.filter(({ file }) => !tests.get(file).length)) console.log(`${file}: no test reaches this file, so no fault was planted`);
  const all = withFaults.filter(({ file }) => tests.get(file).length).flatMap(({ faults }) => faults);
  if (!all.length) {
    console.log("No fault was planted: no changed line that a test reaches has something to break");
    return 0;
  }
  // From every file in turn, so that a limit does not leave out the last files.
  const faults = all.length > max ? all.filter((_, index) => Math.floor((index * max) / all.length) !== Math.floor(((index - 1) * max) / all.length)) : all;
  const folder = mkdtempSync(join(tmpdir(), "unit-faults-"));
  try {
    const { atOnce, limit } = await tryOut(folder, faults, seconds, given.config);
    console.log(`Planting ${faults.length} faults${faults.length < all.length ? ` (${all.length - faults.length} are left out: --max ${all.length} plants all)` : ""}`);
    const unnoticed = [], lost = [], late = [];
    await sideBySide(faults, atOnce, async (fault, number) => {
      const found = await ask(folder, number, { files: [fault.file], fault, config: given.config }, limit);
      if (!found) late.push(number);
      else if (!found.isPlanted) lost.push(number);
      else if (!found.failing.length) unnoticed.push(number);
    });
    const told = (numbers) => numbers.sort((a, b) => a - b).map((number) => `  ${faults[number].told}`).join("\n");
    if (late.length) console.log(`Stopped after ${limit} seconds, which counts as noticed:\n${told(late)}`);
    if (unnoticed.length) console.log(`No test notices these ${unnoticed.length} of ${faults.length}:\n${told(unnoticed)}`);
    if (lost.length) {
      throw new Stop(`${lost.length} faults did not reach the tests, so this says nothing about them. The tests replace this code `
        + `with \`vi.mock\`, or get it in a way of their own, such as a browser or \`server.deps.external\`:\n${told(lost)}`);
    }
    if (!unnoticed.length) console.log(`The tests notice every one of the ${faults.length} faults`);
    return 0;
  } finally {
    running.forEach(stopTree);
    rmSync(folder, { recursive: true, force: true });
  }
}

if (process.argv[2] === "--one") await runOne(process.argv[3]);
else await end(main);
