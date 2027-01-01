// Lets Node import the code of the project as the project's own tools do: without file endings, through the aliases
// of tsconfig.json, and with what Node cannot read itself, such as JSX, enums and decorators.
import { existsSync, readFileSync, realpathSync } from "node:fs";
import module from "node:module";
import { join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { configIn, finderOfModules, stop, toJavaScript } from "./typescript.mjs";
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

/** Styles and pictures, which a bundler knows and Node does not: each class and each picture is its own name. */
const FOR_THE_BUNDLER = /\.(css|s[ac]ss|less|svg|png|jpe?g|gif|webp|avif|ico|woff2?|mp[34]|webm)(\?.*)?$/;

module.registerHooks({
  resolve(name, context, next) {
    if (FOR_THE_BUNDLER.test(name)) return { url: `for-the-bundler:${name}`, shortCircuit: true };
    const found = isOurs(context.parentURL) ? find(name, fileURLToPath(context.parentURL)) : undefined;
    if (!found || found.isExternalLibraryImport || /\.d\.[cm]?ts$/.test(found.resolvedFileName)) return next(name, context);
    return { url: pathToFileURL(found.resolvedFileName).href, shortCircuit: true };
  },
  load(url, context, next) {
    if (url.startsWith("for-the-bundler:")) return { format: "module", source: nameOnly(url), shortCircuit: true };
    const file = url.startsWith("file:") ? fileURLToPath(url) : undefined;
    const watched = file && watchedText(realpathSync(file));
    if (isOurs(url)) return { format: "module", source: toJavaScript(watched ?? readFileSync(file, "utf8"), file, options), shortCircuit: true };
    return watched ? { ...next(url, context), source: watched } : next(url, context);
  },
});

function nameOnly(url) {
  const isStyle = /\.(css|s[ac]ss|less)/.test(url);
  return `export default ${isStyle ? "new Proxy({}, { get: (_, name) => String(name) })" : JSON.stringify(url.replace(/.*[/:]/, ""))};`;
}

function isOurs(url) {
  return /^file:.*\.([cm]?ts|[jt]sx)$/.test(url) && !url.includes("/node_modules/");
}

/** A tsconfig.json can leave its options to others, which it names in `references`. */
function optionsIn(file) {
  const { options, projectReferences = [] } = configIn(file);
  const others = projectReferences.map(({ path }) => [join(path, "tsconfig.json"), path].find(existsSync)).filter(Boolean);
  return Object.assign({}, ...others.map(optionsIn), options);
}
