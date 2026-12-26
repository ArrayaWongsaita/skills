// Written by the vitest-unit skill. Runs the unit tests that use a changed file, and names the changed files that none uses.
//
//   unit-changed.mjs                  for what is not committed yet, new files included
//   unit-changed.mjs --since main     for everything since the branch left main
//   unit-changed.mjs --config <file>  with another configuration of Vitest
//   … -- --reporter=verbose           what follows goes to Vitest
//
// Ends as Vitest does, and with 2 when it stops before a run.
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import { dirname, join, resolve } from "node:path";
import { changedFiles, end, readArguments, startOf, Stop, testsOf } from "./unit-files.mjs";

/** Documents, pictures, styles, lock files and what starts with a dot: nobody expects a unit test of these. */
const NEEDS_NO_WORD = /\.(mdx?|png|jpe?g|gif|svg|webp|avif|ico|woff2?|ttf|pdf|css|s[ac]ss|less|lock)$|(^|\/)(\.[^/]+|LICENSE|pnpm-lock\.yaml|package-lock\.json|bun\.lockb)(\/|$)/;

await end(async () => {
  const { since, config, rest } = readArguments(["--since", "--config"]);
  const { files, deleted } = changedFiles(startOf(since), since);
  const tests = await testsOf(files, config);
  const used = files.filter((file) => tests.get(file).length);
  const unused = files.filter((file) => !tests.get(file).length && !NEEDS_NO_WORD.test(file));
  if (!used.length && !deleted.length) {
    if (unused.length) throw new Stop(`No unit test uses what changed, so nothing was run:\n  ${unused.join("\n  ")}`);
    console.error("Nothing to run: only documents, pictures, styles or settings changed.");
    return 0;
  }
  if (!since) console.error("(Only uncommitted work was looked at. For commits too: --since <branch or commit>.)");
  if (unused.length) console.error(`No unit test uses these changed files. Does one of them hold a rule?\n  ${unused.join("\n  ")}`);
  if (deleted.length) console.error(`Code was deleted or moved. Nothing says which tests used it, so all are run:\n  ${deleted.join("\n  ")}`);
  const cli = join(dirname(createRequire(resolve("package.json")).resolve("vitest/package.json")), "vitest.mjs");
  // The files are handed over by name: `--changed` of Vitest 3 and 4 misses names that are not ASCII.
  const what = deleted.length ? ["run"] : ["related", "--run", ...used.map((file) => resolve(file))];
  // A part of the tests cannot reach a limit that is set for the coverage of all.
  const flags = ["--allowOnly=false", "--passWithNoTests=false", "--coverage.enabled=false", ...(config ? ["--config", config] : [])];
  return spawnSync(process.execPath, [cli, ...what, ...flags, ...rest], { stdio: "inherit" }).status ?? 1;
});
