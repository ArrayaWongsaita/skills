import { appendFileSync } from "node:fs";
import { afterEach } from "vitest";

afterEach(({ task }) => appendFileSync(".unit-log.jsonl", `${JSON.stringify({ test: task.name, file: task.file.name })}\n`));
