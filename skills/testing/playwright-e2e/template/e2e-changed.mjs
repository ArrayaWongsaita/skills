// Written by the playwright-e2e skill. Runs the end-to-end tests of what changed. Needs Node 20.11 and Playwright 1.56.
//
//   e2e-changed.mjs                   the tests for what is not committed yet, new files included
//   e2e-changed.mjs --since main      the tests for everything since the branch left main
//   e2e-changed.mjs @cart @login      the tests of these areas
//   … --config <file>                 another configuration of Playwright
//   … -- --headed                     what follows goes to the run
//
// areas.json beside this file says which code belongs to which tag. The script ends with 2 when it stops before a run,
// with 0 when nothing had to run, else as Playwright does.
import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { dirname, join, relative, sep } from "node:path";

const here = import.meta.dirname;
const project = folderWithPackage(here);
const slashes = (path) => path.split(sep).join("/");
const own = ["areas.json", "e2e-changed.mjs"].map((name) => slashes(relative(project, join(here, name))));
const mapName = own[0];

class Stop extends Error {}

function folderWithPackage(folder) {
  while (!existsSync(join(folder, "package.json")) && dirname(folder) !== folder) folder = dirname(folder);
  return folder;
}

function readArguments(given) {
  const areas = [], options = { areas, since: undefined, config: undefined, forRun: [] };
  for (let i = 0; i < given.length; i++) {
    const [flag, joined] = given[i].split(/=(.*)/s);
    if (flag === "--") {
      options.forRun = given.slice(i + 1).filter((argument) => argument !== "--");
      break;
    }
    if (flag === "--since" || flag === "--config") {
      const value = joined ?? given[++i];
      if (!value || value.startsWith("--")) throw new Stop(`${flag} needs a value`);
      options[flag.slice(2)] = value;
    } else if (flag.startsWith("@")) areas.push(given[i]);
    else throw new Stop(`unknown argument ${given[i]}. Arguments for Playwright go after --`);
  }
  if (areas.length && options.since) throw new Stop("give either areas or --since, not both");
  return options;
}

function readMap() {
  let map;
  try {
    map = JSON.parse(readFileSync(join(here, "areas.json"), "utf8"));
  } catch (reason) {
    throw new Stop(`${mapName} cannot be read as JSON: ${reason.message}`);
  }
  const { areas, ignore = [], setupProjects = [], ...unknown } = map;
  const isList = (value) => Array.isArray(value) && value.every((entry) => typeof entry === "string");
  if (Object.keys(unknown).length) throw new Stop(`${mapName} has an unknown key: ${Object.keys(unknown).join(", ")}`);
  if (!areas || typeof areas !== "object") throw new Stop(`${mapName} needs "areas": a tag, such as "@cart", with a list of patterns`);
  for (const [tag, patterns] of Object.entries(areas)) {
    if (!/^@\S+$/.test(tag)) throw new Stop(`${mapName}: the area "${tag}" has to start with @, like the tag of a test`);
    if (!isList(patterns)) throw new Stop(`${mapName}: ${tag} needs a list of patterns`);
  }
  if (!isList(ignore) || !isList(setupProjects)) throw new Stop(`${mapName}: "ignore" and "setupProjects" are lists of texts`);
  return { areas, ignore, setupProjects };
}

/** `*` stands for a part of one name, `**` for any folders. Everything else is a letter, also the brackets of Next.js. */
function fits(path, pattern) {
  const source = pattern.split(/(\*\*\/|\*\*|\*)/).map((part) =>
    ({ "**/": "(?:.*/)?", "**": ".*", "*": "[^/]*" })[part] ?? part.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  return new RegExp(`^${source.join("")}$`, "s").test(path);
}

function git(...args) {
  const run = spawnSync("git", args, { cwd: project, encoding: "utf8", maxBuffer: 2 ** 28 });
  if (run.error) throw new Stop(`git does not run: ${run.error.message}`);
  if (run.status !== 0) throw new Stop(`git says: ${run.stderr.trim()}`);
  return run.stdout;
}

function changedFiles() {
  const names = git("diff", "--name-only", "-z", "--no-renames", "HEAD") + git("ls-files", "--others", "--exclude-standard", "-z");
  return names.split("\0").filter((name) => name && !own.includes(name)).sort();
}

function playwright(args, options) {
  let cli;
  try {
    cli = createRequire(join(project, "package.json")).resolve("@playwright/test/cli");
  } catch {
    throw new Stop(`@playwright/test is not installed in ${project}`);
  }
  return spawnSync(process.execPath, [cli, "test", ...args], { cwd: project, encoding: "utf8", maxBuffer: 2 ** 28, ...options });
}

/** The tests as Playwright lists them: `line` for --test-list, `file`, `tags` and `project`. */
function listTests(args) {
  const { PLAYWRIGHT_JSON_OUTPUT_NAME, PLAYWRIGHT_JSON_OUTPUT_FILE, PLAYWRIGHT_JSON_OUTPUT_DIR, ...env } = process.env;
  const run = playwright([...args, "--list", "--reporter=json"], { env });
  let report;
  try {
    report = JSON.parse(run.stdout.slice(run.stdout.search(/^\{/m)));
  } catch {
    throw new Stop(`Playwright does not list the tests:\n${run.stderr || run.stdout}`);
  }
  if (report.errors.length) throw new Stop(`Playwright cannot read the tests:\n${report.errors.map((error) => error.message).join("\n")}`);
  const tests = [];
  const walk = (suite, titles) => {
    for (const spec of suite.specs ?? []) {
      for (const { projectName } of spec.tests) {
        const line = [...(projectName ? [`[${projectName}]`] : []), spec.file, ...titles, spec.title].join(" › ");
        tests.push({ line, file: spec.file, name: [spec.file, ...titles, spec.title].join(" › "), project: projectName,
                     tags: spec.tags.map((tag) => `@${tag.replace(/^@/, "")}`) });
      }
    }
    for (const inner of suite.suites ?? []) walk(inner, [...titles, inner.title]);
  };
  for (const file of report.suites) walk(file, []);
  return tests;
}

function runTests(chosen, args) {
  const folder = mkdtempSync(join(tmpdir(), "e2e-changed-"));
  try {
    const list = join(folder, "tests.txt");
    writeFileSync(list, chosen.map((test) => test.line + "\n").join(""));
    const run = playwright([...args, `--test-list=${list}`], { stdio: "inherit" });
    return run.status ?? 1;
  } finally {
    rmSync(folder, { recursive: true, force: true });
  }
}

function main() {
  const say = (text) => console.error(text);
  const options = readArguments(process.argv.slice(2));
  const map = readMap();
  const config = options.config ? [`--config=${options.config}`] : [];
  const known = Object.keys(map.areas);

  const tags = new Set(options.areas);
  const nameless = options.areas.filter((tag) => !known.includes(tag));
  if (nameless.length) throw new Stop(`no area ${nameless.join(", ")} in ${mapName}. It has ${known.join(", ")}`);
  if (!options.areas.length) {
    const unknown = [];
    for (const path of changedFiles()) {
      if (map.ignore.some((pattern) => fits(path, pattern))) continue;
      const hit = known.filter((tag) => map.areas[tag].some((pattern) => fits(path, pattern)));
      if (hit.length) say(`${path}: ${hit.join(" ")}`);
      else unknown.push(path);
      hit.forEach((tag) => tags.add(tag));
    }
    if (unknown.length) {
      throw new Stop(`These files belong to no area, so nothing was run:\n  ${unknown.join("\n  ")}\n`
        + `Add each to the area whose tests would notice a fault in it, or to "ignore", in ${mapName}.`);
    }
    if (!tags.size) {
      say("Nothing to run: every changed file is ignored.");
      return 0;
    }
  }

  const tests = listTests(config).filter((test) => !map.setupProjects.includes(test.project));
  const without = tests.filter((test) => !test.tags.some((tag) => known.includes(tag)));
  if (without.length) {
    throw new Stop(`These tests have no tag of an area, so they would never be chosen:\n  ${[...new Set(without.map((test) => test.name))].join("\n  ")}\n`
      + `Give each a tag of ${known.join(", ")}, or name its project under "setupProjects" in ${mapName} when it only prepares.`);
  }
  const empty = [...tags].filter((tag) => !tests.some((test) => test.tags.includes(tag)));
  if (empty.length) throw new Stop(`No test has the tag ${empty.join(", ")}, so nothing guards that area. Nothing was run.`);

  const chosen = tests.filter((test) => test.tags.some((tag) => tags.has(tag)));
  say(`Running ${chosen.length} of ${tests.length} tests: ${[...tags].join(" ")}`);
  return runTests(chosen, [...config, ...options.forRun]);
}

try {
  process.exitCode = main();
} catch (reason) {
  if (!(reason instanceof Stop)) throw reason;
  console.error(reason.message);
  process.exitCode = 2;
}
