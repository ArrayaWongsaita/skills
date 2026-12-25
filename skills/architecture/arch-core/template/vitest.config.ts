import { configDefaults, defineConfig } from "vitest/config";

export default defineConfig({
  resolve: { tsconfigPaths: true },
  // Skills can be installed in a hidden folder of the project, and some bring tests of their own.
  test: { exclude: [...configDefaults.exclude, "**/.*/**"] },
});
