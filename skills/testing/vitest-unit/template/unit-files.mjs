// Written by the vitest-unit skill. What unit-changed.mjs and unit-faults.mjs share. Needs Node 20.16 and Vitest 3.2.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, relative, resolve, sep } from "node:path";
import { Writable } from "node:stream";

export class Stop extends Error {}
/** For `git diff`: whatever the user has set for colours, prefixes or a tool of their own. */
export const PLAIN = ["--no-ext-diff", "--no-textconv", "--no-color"];

let folder = import.meta.dirname;
while (!existsSync(join(folder, "package.json")) && dirname(folder) !== folder) folder = dirname(folder);
process.chdir(folder);
// As the command line of Vitest does it: a configuration can ask for these, and leaves out a plugin of the app then.
process.env.VITEST = process.env.TEST = "true";
process.env.NODE_ENV ??= "test";

const slashes = (path) => path.split(sep).join("/");
export const isCode = (path) => /\.[mc]?[jt]sx?$/.test(path) && !/\.d\.[mc]?ts$/.test(path);
/** Known by its name. Tests with other names are known to Vitest: see `testsOf`. */
export const isTest = (path) => /\.(test|spec|bench)\.[mc]?[jt]sx?$|(^|\/)__(tests|mocks)__\//.test(path);
/** Our own scripts are no work of the project. */
export const isOwn = (path) => /(^|\/)unit-(files|changed|faults)\.mjs$/.test(path);
export const nowhere = () => new Writable({ write: (_text, _encoding, done) => done() });

export function git(...args) {
  const run = spawnSync("git", args, { encoding: "utf8", maxBuffer: 2 ** 28 });
  if (run.error) throw new Stop(`git does not run: ${run.error.message}`);
  if (run.status !== 0) throw new Stop(`git says: ${run.stderr.trim()}`);
  return run.stdout;
}

/** The value behind each flag of `flags`, and in `rest` what stands after `--`. */
export function readArguments(flags) {
  const given = process.argv.slice(2), values = { rest: [] };
  for (let i = 0; i < given.length; i++) {
    const [flag, joined] = given[i].split(/=(.*)/s);
    if (flag === "--") {
      values.rest = given.slice(i + 1).filter((argument) => argument !== "--");
      break;
    }
    if (!flags.includes(flag)) throw new Stop(`unknown argument ${given[i]}. There is ${flags.join(", ")}`);
    const value = joined ?? given[++i];
    if (!value || value.startsWith("--")) throw new Stop(`${flag} needs a value`);
    values[flag.slice(2)] = value;
  }
  return values;
}

/** The commit to compare with: the last one, or where this branch left `since`. */
export function startOf(since) {
  const commit = (ref) => spawnSync("git", ["rev-parse", "--verify", "--quiet", "--end-of-options", `${ref}^{commit}`], { encoding: "utf8" }).stdout?.trim();
  git("rev-parse", "--git-dir");
  if (!commit("HEAD")) throw new Stop("git has no commit yet to compare with");
  if (!since) return commit("HEAD");
  if (!commit(since)) throw new Stop(`git knows no commit ${since}`);
  return git("merge-base", commit(since), "HEAD").trim();
}

/** What changed since a commit, new files included, as paths from the project; and the code files that were deleted. */
export function changedFiles(start, since) {
  const top = git("rev-parse", "--show-toplevel").replace(/\r?\n$/, "");
  const names = git("-C", top, "diff", ...PLAIN, "--name-only", "-z", "--no-renames", start) + git("-C", top, "ls-files", "--others", "--exclude-standard", "-z");
  const paths = [...new Set(names.split("\0").filter(Boolean).map((name) => slashes(relative(folder, join(top, name)))))].filter((path) => !isOwn(path)).sort();
  if (!paths.length) {
    throw new Stop(since ? `Nothing changed since ${since}, so nothing was run.`
      : "Nothing is uncommitted, so nothing was run. For work that is committed: --since <branch or commit>.");
  }
  const files = paths.filter((path) => existsSync(path));
  return { files, deleted: paths.filter((path) => !files.includes(path) && isCode(path) && !isTest(path) && !path.startsWith("../")) };
}

/** For each file the test files that use it, itself when it is one. */
export async function testsOf(files, config) {
  const { createVitest } = await import("vitest/node");
  const options = { watch: false, reporters: [{}], ...(config && { config }) };
  const vitest = await createVitest("test", options, {}, { stdout: nowhere(), stderr: nowhere() });
  try {
    const tests = new Map();
    for (const file of files) {
      vitest.config.related = [resolve(file)];
      tests.set(file, (await vitest.getRelevantTestSpecifications()).map((test) => slashes(relative(folder, test.moduleId))));
    }
    return tests;
  } finally {
    await vitest.close();
  }
}

export async function end(main) {
  try {
    process.exit(await main());
  } catch (reason) {
    if (!(reason instanceof Stop)) throw reason;
    console.error(reason.message);
    process.exit(2);
  }
}
