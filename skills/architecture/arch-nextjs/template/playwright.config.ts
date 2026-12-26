import { defineConfig } from "@playwright/test";

const PORT = 3123;

/** `pnpm browser` builds first: what is tried here is what will run. */
export default defineConfig({
  testDir: "test/browser",
  testMatch: "**/*.browser.ts",
  fullyParallel: true,
  outputDir: ".next/browser",
  reporter: "list",
  use: { baseURL: `http://localhost:${PORT}`, channel: "chrome" },
  webServer: { command: `pnpm exec next start -p ${PORT}`, url: `http://localhost:${PORT}` },
});
