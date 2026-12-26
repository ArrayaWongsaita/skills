// Written by the playwright-e2e skill. Runs the end-to-end tests of what changed. Needs Node 20.11 and Playwright 1.56.
//
//   e2e-changed.mjs                   the tests for what is not committed yet, new files included
//   e2e-changed.mjs --since main      the tests for everything since the branch left main
//   e2e-changed.mjs @cart @login      the tests of these areas
//   … --config <file>                 another configuration of Playwright
//   … --last-failed                   only those of them that failed in the last run
//   … -- --headed                     what follows goes to the run
//
// areas.json beside this file says which code belongs to which tag. The script ends with 2 when it stops before a run,
// with 0 when nothing had to run, else as Playwright does.
import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { dirname, extname, join, relative, sep } from "node:path";

const here = import.meta.dirname;
const project = folderWithPackage(here);
const slashes = (path) => path.split(sep).join("/");
const own = ["areas.json", "e2e-changed.mjs"].map((name) => slashes(relative(project, join(here, name))));
const mapName = own[0];
const CODE = [".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs"];

class Stop extends Error {}

function folderWithPackage(folder) {
  while (!existsSync(join(folder, "package.json")) && dirname(folder) !== folder) folder = dirname(folder);
  return folder;
}

function readArguments(given) {
  const areas = [], options = { areas, since: undefined, config: undefined, lastFailed: [], forRun: [] };
  for (let i = 0; i < given.length; i++) {
    const [flag, joined] = given[i].split(/=(.*)/s);
    if (flag === "--") {
      options.forRun = given.slice(i + 1).filter((argument) => argument !== "--");
      break;
    }
    if (flag === "--last-failed") {
      options.lastFailed = [flag];
      continue;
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

/** The commit to compare with. */
function startOf(since) {
  const commit = (ref) => spawnSync("git", ["rev-parse", "--verify", "--quiet", "--end-of-options", `${ref}^{commit}`], { cwd: project, encoding: "utf8" }).stdout?.trim();
  git("rev-parse", "--git-dir");
  if (!commit("HEAD")) throw new Stop("git has no commit yet to compare with. Name the areas instead");
  if (!since) return commit("HEAD");
  if (!commit(since)) throw new Stop(`git knows no commit ${since}`);
  return git("merge-base", commit(since), "HEAD").trim();
}

/** What changed since a commit, new files included, as paths from the project: `../` for the rest of the repository. */
function changedFiles(start) {
  const top = git("rev-parse", "--show-toplevel").replace(/\r?\n$/, "");
  const names = git("-C", top, "diff", "--name-only", "-z", "--no-renames", start) + git("-C", top, "ls-files", "--others", "--exclude-standard", "-z");
  return [...new Set(names.split("\0").filter(Boolean).map((name) => slashes(relative(project, join(top, name)))))]
    .filter((path) => !own.includes(path)).sort();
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

/** The tests as Playwright lists them: `line` for --test-list, `file` from the project, `tags` and `project`. */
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
  const fromProject = (path) => slashes(relative(project, path));
  const walk = (suite, titles) => {
    for (const spec of suite.specs ?? []) {
      for (const { projectName } of spec.tests) {
        const line = [...(projectName ? [`[${projectName}]`] : []), spec.file, ...titles.filter(Boolean), spec.title].join(" › ");
        tests.push({ line, file: fromProject(join(report.config.rootDir, spec.file)), name: [spec.file, ...titles, spec.title].join(" › "), project: projectName,
                     tags: spec.tags.map((tag) => `@${tag.replace(/^@/, "")}`) });
      }
    }
    for (const inner of suite.suites ?? []) walk(inner, [...titles, inner.title]);
  };
  for (const file of report.suites) walk(file, []);
  return { tests, folders: report.config.projects.map(({ testDir }) => fromProject(testDir)) };
}

function runTests(chosen, config, extra) {
  const folder = mkdtempSync(join(tmpdir(), "e2e-changed-"));
  try {
    const list = join(folder, "tests.txt");
    writeFileSync(list, chosen.map((test) => test.line + "\n").join(""));
    const args = [...config, `--test-list=${list}`];
    // Playwright ends with 0 when a line of the list, or a further argument, leaves no test. So ask before the run.
    const found = new Set(listTests(args).tests.map((test) => test.line));
    const lost = chosen.filter((test) => !found.has(test.line));
    if (lost.length) {
      throw new Stop(`Playwright does not find these tests by their titles, so nothing was run:\n  ${lost.map((test) => test.name).join("\n  ")}\n`
        + "Give them titles without ›, a line break, or a space at either end.");
    }
    const lines = new Set(chosen.map((test) => test.line));
    if (extra.length && !extra.some((argument) => /^--(ui|debug)/.test(argument))
      && !listTests([...args, ...extra]).tests.some((test) => lines.has(test.line))) {
      throw new Stop(`${extra.join(" ")} leaves none of the ${chosen.length} chosen tests, so nothing was run.`);
    }
    return playwright([...args, "--forbid-only", ...extra], { stdio: "inherit" }).status ?? 1;
  } finally {
    rmSync(folder, { recursive: true, force: true });
  }
}

const say = (text) => console.error(text);

/** Sorts the changed files: `tags` of the areas they are in, `rest` for those that are in none and not ignored. */
function sortByArea(paths, map) {
  const tags = new Set(), rest = [];
  for (const path of paths) {
    const hit = Object.keys(map.areas).filter((tag) => map.areas[tag].some((pattern) => fits(path, pattern)));
    if (hit.length) say(`${path}: ${hit.join(" ")}`);
    else if (map.ignore.some((pattern) => fits(path, pattern))) say(`${path}: ignored`);
    else rest.push(path);
    hit.forEach((tag) => tags.add(tag));
  }
  return { tags, rest };
}

/** The files that these test files import, and what those import. An alias, such as `@/pages/cart` or `@pages/cart`, stands
 * for every file of the project whose path ends with what follows its first part. */
function importedBy(testFiles) {
  const code = git("ls-files", "--cached", "--others", "--exclude-standard", "-z").split("\0").filter((path) => CODE.includes(extname(path)));
  const bare = (path) => path.replace(/\.[^./]+$/, "").replace(/\/index$/, "");
  const withAlias = (name) => name.includes("/") ? code.filter((path) => `/${bare(path)}`.endsWith(name.slice(name.indexOf("/")))) : [];
  const seen = new Set(testFiles), open = [...testFiles];
  while (open.length) {
    const file = open.pop();
    if (!existsSync(join(project, file))) continue;
    for (const [, written] of readFileSync(join(project, file), "utf8").matchAll(/\b(?:from|import|require)\s*\(?\s*["'`]([^"'`]+)["'`]/g)) {
      const name = written.replace(/\.[mc]?[jt]sx?$/, "");
      const found = name.startsWith(".") ? filesAt(slashes(relative(project, join(project, dirname(file), name)))) : withAlias(name);
      open.push(...found.filter((path) => !seen.has(path)));
      found.forEach((path) => seen.add(path));
    }
  }
  return seen;
}

const filesAt = (path) => [path, ...CODE.map((ending) => path + ending), ...CODE.map((ending) => `${path}/index${ending}`)]
  .filter((file) => CODE.includes(extname(file)) && existsSync(join(project, file)));

/** The lines of the tests that changed test code is for. Stops when a file in `rest` belongs to no area and to no test. */
function testsOfTestCode(paths, rest, listed, tests, start, listAgain) {
  const lines = new Set(), helpers = [], unknown = [];
  const prepares = new Set(listed.tests.map((test) => test.file).filter((file) => !tests.some((test) => test.file === file)));
  for (const path of paths) {
    const ofSpec = tests.filter(({ file }) => path === file || path.startsWith(`${file}-snapshots/`));
    ofSpec.forEach((test) => lines.add(test.line));
    if (ofSpec.length) say(`${path}: its own tests`);
    else if (!rest.includes(path)) continue;
    else if (prepares.has(path) || !CODE.includes(extname(path)) || !listed.folders.some((folder) => !folder || path.startsWith(`${folder}/`))) unknown.push(path);
    else if (existsSync(join(project, path))) helpers.push(path);
    else if (/setup/i.test(path)) unknown.push(path);
    else say(`${path}: deleted, no test is left to run for it`);
  }
  // --only-changed answers for all changes at once, so look first whether a test imports each of them.
  const imported = helpers.length ? importedBy([...new Set(tests.map((test) => test.file))]) : new Set();
  unknown.push(...helpers.filter((path) => !imported.has(path)));
  const used = helpers.filter((path) => imported.has(path));
  if (used.length && !unknown.length) {
    const found = listAgain([`--only-changed=${start}`]);
    if (found.length) say(`${used.join(", ")}: the tests that import them`);
    else unknown.push(...used);
    found.forEach((test) => lines.add(test.line));
  }
  if (unknown.length) {
    throw new Stop(`These files belong to no area, so nothing was run:\n  ${unknown.join("\n  ")}\n`
      + `Add each to the area whose tests would notice a fault in it, or to "ignore", in ${mapName}.`);
  }
  return lines;
}

function main() {
  const options = readArguments(process.argv.slice(2));
  const map = readMap();
  const config = options.config ? [`--config=${options.config}`] : [];
  const known = Object.keys(map.areas);
  const nameless = options.areas.filter((tag) => !known.includes(tag));
  if (nameless.length) throw new Stop(`no area ${nameless.join(", ")} in ${mapName}. It has ${known.join(", ")}`);

  let tags = new Set(options.areas), rest = [], paths = [], start;
  if (!tags.size) {
    start = startOf(options.since);
    paths = changedFiles(start);
    if (!paths.length) {
      throw new Stop(options.since ? `Nothing changed since ${options.since}, so nothing was run.`
        : "Nothing is uncommitted, so nothing was run. For work that is committed: --since <branch or commit>.");
    }
    ({ tags, rest } = sortByArea(paths, map));
    if (!options.since) say("(Only uncommitted work was looked at. For commits too: --since <branch or commit>.)");
    if (!tags.size && !rest.length) {
      say("Nothing to run: every changed file is ignored.");
      return 0;
    }
  }

  const prepares = (test) => map.setupProjects.includes(test.project);
  const listed = listTests(config);
  const tests = listed.tests.filter((test) => !prepares(test));
  const without = tests.filter((test) => !test.tags.some((tag) => known.includes(tag)));
  if (without.length) {
    throw new Stop(`These tests have no tag of an area, so they would never be chosen:\n  ${[...new Set(without.map((test) => test.name))].join("\n  ")}\n`
      + `Give each a tag of ${known.join(", ")}, or name its project under "setupProjects" in ${mapName} when it only prepares.`);
  }
  const lines = testsOfTestCode(paths, rest, listed, tests, start, (args) => listTests([...config, ...args]).tests.filter((test) => !prepares(test)));
  const empty = [...tags].filter((tag) => !tests.some((test) => test.tags.includes(tag)));
  if (empty.length) throw new Stop(`No test has the tag ${empty.join(", ")}, so nothing guards that area. Nothing was run.`);

  const chosen = tests.filter((test) => lines.has(test.line) || test.tags.some((tag) => tags.has(tag)));
  if (!chosen.length) return 0;
  say(`Running ${chosen.length} of ${tests.length} tests.`);
  return runTests(chosen, config, [...options.lastFailed, ...options.forRun]);
}

try {
  process.exitCode = main();
} catch (reason) {
  if (!(reason instanceof Stop)) throw reason;
  console.error(reason.message);
  process.exitCode = 2;
}
