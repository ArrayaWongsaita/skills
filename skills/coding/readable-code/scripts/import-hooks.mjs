// Lets Node import the code of the project as the project's own tools do: without file endings, through the aliases
// of tsconfig.json, and with what Node cannot read itself, such as JSX, enums, decorators, styles and pictures.
import { existsSync, readFileSync, realpathSync } from "node:fs";
import module from "node:module";
import { basename, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { configIn, fileOf, finderOfModules, stop, toJavaScript } from "./typescript.mjs";
import { watchedText } from "./watch.mjs";

if (!module.registerHooks) stop("this needs Node 22.15 or later");

const [ESNEXT, ES2022, JSX_IS_KEPT, JSX_IS_CALLS] = [99, 9, [undefined, 1, 3], 4];
const configFile = ["tsconfig.json", "jsconfig.json"].map((name) => resolve(name)).find(existsSync);
const own = configFile ? optionsIn(configFile) : {};
const options = {
  ...own, module: ESNEXT, target: ES2022, jsx: JSX_IS_KEPT.includes(own.jsx) ? JSX_IS_CALLS : own.jsx,
  verbatimModuleSyntax: false, sourceMap: false, inlineSourceMap: false,
};
const find = finderOfModules(options);

/** Each class and each picture is its own name. */
const [STYLES, PICTURES] = [/\.(css|s[ac]ss|less)(\?.*)?$/, /\.(svg|png|jpe?g|gif|webp|avif|ico|woff2?|mp[34]|webm)(\?.*)?$/];
const CLASS_NAMES = "export default new Proxy({}, { get: (_, name) => String(name) });";
/** They only tell the bundler where the code may run. */
const MARKS = ["server-only", "client-only"];

module.registerHooks({
  resolve(name, context, next) {
    if (MARKS.includes(name) || STYLES.test(name)) return moduleOf(CLASS_NAMES);
    if (PICTURES.test(name)) return moduleOf(`export default ${JSON.stringify(basename(name))};`);

    const found = isOurs(context.parentURL) ? find(name, fileURLToPath(context.parentURL)) : undefined;
    if (!found || found.isExternalLibraryImport || /\.d\.[cm]?ts$/.test(found.resolvedFileName)) return inPackages(name, context, next);
    return { url: pathToFileURL(found.resolvedFileName).href, shortCircuit: true };
  },
  load(url, context, next) {
    const file = url.startsWith("file:") ? fileURLToPath(url) : undefined;
    const watched = file && watchedText(realpathSync(file));
    if (isOurs(url)) return { format: "module", source: withInnerDefaults(toJavaScript(watched ?? readFileSync(file, "utf8"), file, options)), shortCircuit: true };
    if (isJsonWithoutItsMark(url, context)) return { format: "module", source: `export default ${readFileSync(file, "utf8")};`, shortCircuit: true };
    return watched ? { ...next(url, context), source: watched } : next(url, context);
  },
});

function moduleOf(source) {
  return { url: `data:text/javascript,${encodeURIComponent(source)}`, shortCircuit: true };
}

/** An old package leaves its file endings to the bundler: `next/image` is `next/image.js`. */
function inPackages(name, context, next) {
  try {
    return next(name, context);
  } catch (error) {
    const file = isOurs(context.parentURL) && fileOf(name, fileURLToPath(context.parentURL));
    if (!file) throw error;
    return { url: pathToFileURL(file).href, shortCircuit: true };
  }
}

/** A package in CommonJS that once was a module has its default inside. A bundler takes it out, and Node does not. */
function withInnerDefaults(code) {
  return code.replace(/^import ([\w$]+)((?:, .+)? from (["'])[^."'/].*\3.*;)$/gm, (_, name, rest) => {
    return `import __${name}${rest} const ${name} = __${name}?.__esModule && "default" in __${name} ? __${name}.default : __${name};`;
  });
}

function isOurs(url) {
  return /^file:.*\.([cm]?ts|[jt]sx)$/.test(url) && !url.includes("/node_modules/");
}

/** `import prices from "./prices.json"`, which Node wants to have `with { type: "json" }`. What is loaded with `require` needs no mark. */
function isJsonWithoutItsMark(url, { conditions, importAttributes }) {
  return url.endsWith(".json") && conditions.includes("import") && !importAttributes.type;
}

/** A tsconfig.json can leave its options to others, which it names in `references`. */
function optionsIn(file) {
  const { options, projectReferences = [] } = configIn(file);
  const others = projectReferences.map(({ path }) => [join(path, "tsconfig.json"), path].find(existsSync)).filter(Boolean);
  return Object.assign({}, ...others.map(optionsIn), options);
}
