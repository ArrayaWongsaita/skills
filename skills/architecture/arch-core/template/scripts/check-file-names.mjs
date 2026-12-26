// Every file in src/ ends with what it is and sits in a folder that accepts it. A connected stack adds its own folders.
import { existsSync, readdirSync } from "node:fs";
import { basename, dirname, extname, join } from "node:path";
import architecture from "./architecture.cjs";

const MODULE = "src/modules/<module>";
const PLAIN_SHARED = ["words", "result", "identifier", "events", "together", "jobs", "outside", "http"];
const NO_FOLDER = "no file belongs in this folder";
const CODE = [".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts"];

function placesOf(modules, stacks) {
  const technologies = ["in-memory", "external", ...modules];
  return [
    { folder: `${MODULE}/domain`, kinds: ["entity", "value", "rule", "events", "examples"] },
    { folder: `${MODULE}/application`, kinds: ["use-case", "step", "ports", "view"] },
    ...technologies.map((technology) => ({ folder: `${MODULE}/infrastructure/${technology}`, kinds: ["adapter"] })),
    { folder: `${MODULE}/presentation/http`, kinds: ["http"] },
    { folder: MODULE, kinds: ["public-api"] },
    { folder: "src/hosts", kinds: ["modules", "host"] },
    { folder: "src/shared", kinds: ["value", "ports", "adapters"], names: [...PLAIN_SHARED, ...stacks.map(({ name }) => `${name}-responses`)] },
    ...stacks.map(({ name, layer, kinds }) => ({ folder: `${MODULE}/${layer}/${name}`, kinds, ofStack: name })),
  ];
}

function filesIn(folder) {
  return readdirSync(folder, { withFileTypes: true })
    .filter(({ name }) => !name.startsWith(".") && name !== "__snapshots__")
    .flatMap((entry) => (entry.isDirectory() ? filesIn(join(folder, entry.name)) : [join(folder, entry.name)]));
}

function problemWithTestsOf(rule) {
  const spec = rule.replace(/\.ts$/, ".spec.ts");
  return existsSync(spec) ? null : `write its tests beside it, in ${basename(spec)}`;
}

function problemWith(file, places, ownFolders) {
  if (file === "src/modules/module-map.json") return null;
  const isAsset = !CODE.includes(extname(file));
  const ownFolder = ownFolders.find(([folder, names]) => new RegExp(architecture.pathOfOwnFiles(folder, names)).test(file));
  if (ownFolder) {
    const [folder, names] = ownFolder;
    const isExpected = new RegExp(`(^|\\.)(${names.join("|")})\\.tsx?$`).test(basename(file));
    return isAsset || isExpected ? null : `code files in ${folder}/ are named ${names.join(", ")}`;
  }
  const folder = dirname(file).replace(/^src\/modules\/[^/]+/, MODULE);
  const place = places.find((one) => one.folder === folder);
  if (!place) return NO_FOLDER;
  if (folder === MODULE) {
    const door = `${file.split("/")[2]}.public-api`;
    return [`${door}.ts`, `${door}.spec.ts`].includes(basename(file)) ? null : `only ${door}.ts belongs in this folder`;
  }
  if (place.ofStack && isAsset) return null;
  const { kinds, names = [], ofStack } = place;
  const extension = ofStack ? "tsx?" : "ts";
  const isExpected = new RegExp(`(\\.(${kinds.join("|")})|/(${["-", ...names].join("|")}))(\\.spec)?\\.${extension}$`).test(file);
  if (!isExpected) return `end the name with ${kinds.map((kind) => `.${kind}.ts`).join(" or ")}`;
  return file.endsWith(".rule.ts") ? problemWithTestsOf(file) : null;
}

try {
  const stacks = architecture.stacks();
  const places = placesOf(Object.keys(architecture.moduleMap()), stacks);
  const ownFolders = stacks.flatMap((stack) => Object.entries(stack.ownFolders));
  const problems = filesIn("src").flatMap((file) => {
    const problem = problemWith(file, places, ownFolders);
    return problem ? [`${file}: ${problem}`] : [];
  });
  if (problems.some((problem) => problem.endsWith(NO_FOLDER))) {
    const folders = [...places.map(({ folder }) => folder), ...ownFolders.flatMap(([folder, names]) => (folder === "src" ? names.map((name) => `src/${name}.ts`) : [folder]))];
    problems.push(`Files belong in ${folders.join(", ")}. A new stack registers itself in architecture/stacks/.`);
  }
  if (problems.length > 0) throw new Error(problems.join("\n"));
  console.log("file names ok");
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
