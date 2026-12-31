// Lets Node import the code of the project as the project's own tools do: without file endings, through the aliases
// of tsconfig.json, and with what Node cannot read itself, such as JSX, enums and decorators.
import { existsSync, readFileSync } from "node:fs";
import module from "node:module";
import { join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { configIn, finderOfModules, stop, toJavaScript } from "./typescript.mjs";

if (!module.registerHooks) stop("this needs Node 22.15 or later");

const [ESNEXT, ES2022, JSX_IS_KEPT, JSX_IS_CALLS] = [99, 9, [undefined, 1, 3], 4];
const configFile = ["tsconfig.json", "jsconfig.json"].map((name) => resolve(name)).find(existsSync);
const own = configFile ? optionsIn(configFile) : {};
const options = {
  ...own, module: ESNEXT, target: ES2022, jsx: JSX_IS_KEPT.includes(own.jsx) ? JSX_IS_CALLS : own.jsx,
  verbatimModuleSyntax: false, sourceMap: false, inlineSourceMap: false,
};
const find = finderOfModules(options);

module.registerHooks({
  resolve(name, context, next) {
    const found = isOurs(context.parentURL) ? find(name, fileURLToPath(context.parentURL)) : undefined;
    if (!found || found.isExternalLibraryImport || /\.d\.[cm]?ts$/.test(found.resolvedFileName)) return next(name, context);
    return { url: pathToFileURL(found.resolvedFileName).href, shortCircuit: true };
  },
  load(url, context, next) {
    if (!isOurs(url)) return next(url, context);
    const file = fileURLToPath(url);
    return { format: "module", source: toJavaScript(readFileSync(file, "utf8"), file, options), shortCircuit: true };
  },
});

function isOurs(url) {
  return /^file:.*\.([cm]?ts|[jt]sx)$/.test(url) && !url.includes("/node_modules/");
}

/** A tsconfig.json can leave its options to others, which it names in `references`. */
function optionsIn(file) {
  const { options, projectReferences = [] } = configIn(file);
  const others = projectReferences.map(({ path }) => [join(path, "tsconfig.json"), path].find(existsSync)).filter(Boolean);
  return Object.assign({}, ...others.map(optionsIn), options);
}
