// Runs what the connected stacks bring for `pnpm check`: "checks" in architecture/stacks/<stack>.json.
import { spawnSync } from "node:child_process";
import architecture from "./architecture.cjs";

try {
  for (const { name, checks } of architecture.stacks()) {
    for (const command of checks) {
      const { status } = spawnSync("pnpm", ["exec", ...command.split(" ")], { stdio: "inherit" });
      if (status !== 0) {
        console.error(`${name}: "${command}" found something`);
        process.exitCode = 1;
      }
    }
  }
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
