import { resolve } from "node:path";
import reactHooks from "eslint-plugin-react-hooks";
import tseslint from "typescript-eslint";

export default [
  {
    files: ["src/**/*.tsx", "src/{app,features}/**/*.ts", "src/shared/{blocks,form}/*.ts"],
    ignores: ["src/shared/ui/**"],
    languageOptions: { parser: tseslint.parser, parserOptions: { projectService: true, tsconfigRootDir: resolve(".") } },
    plugins: { "react-hooks": reactHooks, "@typescript-eslint": tseslint.plugin },
    rules: { ...reactHooks.configs["recommended-latest"].rules, "@typescript-eslint/no-floating-promises": "error", "@typescript-eslint/no-misused-promises": "error" },
  },
];
