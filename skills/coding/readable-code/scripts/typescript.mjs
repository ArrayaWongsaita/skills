// The `typescript` package of the project, in one form for all its versions: 7 keeps in other places what 5 and 6 have in one.
import { existsSync, realpathSync } from "node:fs";
import { createRequire } from "node:module";
import { delimiter, dirname, join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

/** `ts` knows the kinds of nodes, such as `ts.isCallExpression(node)` and `ts.SyntaxKind`. */
export const { ts, parse, configIn, finderOfModules, toJavaScript } = await typescriptOfTheProject();

async function typescriptOfTheProject() {
  const from = [join(process.cwd(), "package.json"), ...compilersOnThePath()].find((place) => fileOf("typescript", place));
  if (!from) stop(`typescript is not installed in this project, so nothing was checked. For one run, and without a change here: pnpm --package=typescript -c dlx 'node ${process.argv.slice(1).join(" ")}'`);

  const main = createRequire(from)("typescript");
  if (main.createSourceFile) return fiveOrSix(main);

  const parts = ["typescript/sync", "typescript/ast"].map((name) => fileOf(name, from));
  if (parts.includes(undefined)) stop(`TypeScript ${main.version} gives scripts no way to read code, so nothing was checked: 7.1 does`);
  const [{ API }, ast] = await Promise.all(parts.map((file) => import(pathToFileURL(file).href)));
  return seven(new API({ cwd: process.cwd() }), ast);
}

/** A project in plain JavaScript has none of its own. */
function compilersOnThePath() {
  return process.env.PATH.split(delimiter).map((folder) => join(folder, "tsc")).filter(existsSync).map((file) => realpathSync(file));
}

export function fileOf(name, from) {
  try {
    return createRequire(from).resolve(name);
  } catch {
    return undefined;
  }
}

function fiveOrSix(ts) {
  const withoutFiles = { ...ts.sys, readDirectory: () => [] };
  return {
    ts,
    parse: (file, text) => ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true),
    configIn: (file) => ts.parseJsonConfigFileContent(ts.readConfigFile(file, ts.sys.readFile).config ?? {}, withoutFiles, dirname(file)),
    finderOfModules: (options) => (name, from) => ts.resolveModuleName(name, from, options, ts.sys).resolvedModule,
    toJavaScript: (text, fileName, compilerOptions) => ts.transpileModule(text, { fileName, compilerOptions }).outputText,
  };
}

function seven(api, ast) {
  return {
    ts: ast,
    parse: (file, text) => api.createSourceFile(resolve(file), text).sourceFile,
    configIn: (file) => api.parseConfigFile(file),
    finderOfModules: (options) => {
      const finder = api.createModuleResolver(options);
      return (name, from) => finder.resolveModuleName(name, dirname(from)).resolvedModule;
    },
    toJavaScript: (text, fileName, compilerOptions) => api.transpileModule(text, { fileName, compilerOptions }).outputText,
  };
}

export function stop(why) {
  console.error(why);
  process.exit(2);
}
