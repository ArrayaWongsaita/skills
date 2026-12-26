import { defineConfig } from "@playwright/test";

const port = Number(process.env.PORT ?? 3210);

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  reporter: [["list"], ["./e2e/log.ts"]],
  timeout: 10_000,
  expect: { timeout: 2_000 },
  use: { baseURL: `http://localhost:${port}`, channel: "chrome" },
  webServer: { command: "node server.mjs", port, env: { PORT: String(port) } },
});
