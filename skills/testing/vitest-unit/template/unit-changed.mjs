// Written by the vitest-unit skill. Runs the unit tests that use a changed file, and names the changed files that none uses.
//
//   unit-changed.mjs                  for what is not committed yet, new files included
//   unit-changed.mjs --since main     for everything since the branch left main
//   … -- --reporter=verbose           what follows goes to Vitest
//
// Ends as Vitest does, and with 2 when it stops before a run.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join, resolve } from "node:path";
import { changedFiles, end, isCode, isTest, reachOf, readArguments, startOf, Stop } from "./unit-files.mjs";

await end(async () => {
  const { since, rest } = readArguments(["--since"]);
  const start = startOf(since);
  const paths = changedFiles(start, since);
  const files = paths.filter((path) => existsSync(path) && !isTest(path) && (isCode(path) || /\.(json|ya?ml|csv)$/.test(path)));
  const { all, reach } = await reachOf(files, start);
  const unreached = files.filter((file) => !reach.get(file));
  if (!all) {
    if (unreached.length) throw new Stop(`No unit test uses what changed, so nothing was run:\n  ${unreached.join("\n  ")}`);
    console.error("Nothing to run: no code changed that a unit test could use.");
    return 0;
  }
  if (!since) console.error("(Only uncommitted work was looked at. For commits too: --since <branch or commit>.)");
  if (unreached.length) console.error(`No unit test uses these changed files. Does one of them hold a rule?\n  ${unreached.join("\n  ")}`);
  const cli = join(dirname(createRequire(resolve("package.json")).resolve("vitest/package.json")), "vitest.mjs");
  return spawnSync(process.execPath, [cli, "run", "--changed", start, "--allowOnly=false", ...rest], { stdio: "inherit" }).status ?? 1;
});
