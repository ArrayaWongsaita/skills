import { appendFileSync } from "node:fs";
import type { FullConfig, FullResult, Reporter, Suite } from "@playwright/test/reporter";

/** Keeps a line for each run, to see how long the suite takes. */
export default class Log implements Reporter {
  private tests: string[] = [];
  onBegin(_: FullConfig, suite: Suite) {
    this.tests = suite.allTests().map((test) => test.title);
  }
  onEnd({ status, duration }: FullResult) {
    if (process.argv.includes("--list")) return;
    appendFileSync(".e2e-log.jsonl", JSON.stringify({ status, duration, tests: this.tests }) + "\n");
  }
}
