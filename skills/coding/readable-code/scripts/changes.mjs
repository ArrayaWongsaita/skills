// What changed since the last commit.
import { execFileSync } from "node:child_process";
import { join } from "node:path";

/** For each changed file the numbers of its new lines, or "all" when the file is new. Nothing where there is no commit to compare with. */
export function changedLines() {
  try {
    const root = git("rev-parse", "--show-toplevel").trim();
    const untracked = git("ls-files", "--others", "--exclude-standard", "--full-name", root).split("\n").filter(Boolean);
    const changed = git("diff", "HEAD", "--unified=0", "--no-color", "--no-ext-diff", "--dst-prefix=b/").split(/^\+\+\+ b\//m).slice(1);
    return new Map([
      ...untracked.map((name) => [join(root, name), "all"]),
      ...changed.map((part) => [join(root, part.split("\n")[0].trimEnd()), newLinesIn(part)]),
    ]);
  } catch {
    return undefined;
  }
}

function newLinesIn(diff) {
  const blocks = [...diff.matchAll(/^@@ -\S+ \+(\d+)(?:,(\d+))? @@/gm)];
  return new Set(blocks.flatMap(([, start, count = "1"]) => Array.from({ length: Number(count) }, (_, index) => Number(start) + index)));
}

function git(...args) {
  return execFileSync("git", ["-c", "core.quotePath=false", ...args], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"], maxBuffer: 2 ** 28 });
}
