import { appendFileSync } from "node:fs";
import { defineConfig } from "vitest/config";

// The log is for the trial: one line for each start of Vitest, and one for each test that ran.
appendFileSync(".unit-log.jsonl", `${JSON.stringify({ start: process.argv.slice(1) })}\n`);

export default defineConfig({ test: { setupFiles: ["./log-tests.ts"] } });
