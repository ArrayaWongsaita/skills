// What the project says about itself: which module may use which, and which stacks are connected.
// Every checker reads it here, so a mistake in these files stops them with the name of the file.
const { existsSync, readdirSync, readFileSync } = require("node:fs");
const { basename } = require("node:path");

const MODULES = "src/modules";
const MODULE_MAP = `${MODULES}/module-map.json`;
const STACKS = "architecture/stacks";
const FIELDS = ["skill", "layer", "packages", "kinds", "ownFolders", "order", "apart", "lint", "checks"];

const isListOfText = (value) => Array.isArray(value) && value.every((item) => typeof item === "string");

function readJson(file) {
  try {
    return JSON.parse(readFileSync(file, "utf8"));
  } catch (error) {
    throw new Error(`${file}: ${error.message}`);
  }
}

function assertNoCircle(map, name, trail = []) {
  if (trail.includes(name)) throw new Error(`${MODULE_MAP} has a circle: ${[...trail, name].join(" -> ")}`);
  for (const next of map[name]) assertNoCircle(map, next, [...trail, name]);
}

function moduleMap() {
  const map = readJson(MODULE_MAP);
  const names = Object.keys(map);
  for (const [name, allowed] of Object.entries(map)) {
    if (!isListOfText(allowed)) throw new Error(`${MODULE_MAP}: "${name}" needs a list of module names, such as []`);
    const unknown = allowed.find((other) => !names.includes(other));
    if (unknown) throw new Error(`${MODULE_MAP}: "${name}" uses "${unknown}", which the map does not list`);
  }
  for (const entry of readdirSync(MODULES, { withFileTypes: true })) {
    const isModule = entry.isDirectory() && !entry.name.startsWith(".");
    if (isModule && !names.includes(entry.name)) throw new Error(`${MODULE_MAP} does not list the module "${entry.name}"`);
  }
  names.forEach((name) => assertNoCircle(map, name));
  return map;
}

/** What the own files of a stack are called. `src` stands for the files that a framework wants directly there, and for nothing below. */
const pathOfOwnFiles = (folder, names) => (folder === "src" ? `^src/(${names.join("|")})\\.tsx?$` : `^${folder}/`);

/** `pnpm run stacks` runs the "checks" of the stacks. A package.json that the project wrote itself may not know it yet, so follow the scripts that `check` calls. */
function checkRunsTheStacks() {
  const { scripts = {} } = readJson("package.json");
  const called = new Set(["check"]);
  for (const name of called) for (const word of (scripts[name] ?? "").split(/[^\w:.-]+/)) if (Object.hasOwn(scripts, word)) called.add(word);
  return called.has("stacks");
}

function problemWith({ name, skill, layer, packages, kinds, ownFolders, order, apart, lint, checks, ...others }) {
  const unknown = Object.keys(others)[0];
  if (unknown) return `"${unknown}" is not a field. The fields are ${FIELDS.join(", ")}`;
  if (["http", "in-memory", "external"].includes(name)) return `"${name}" is a folder of the contract, so a stack cannot use this name`;
  if (typeof skill !== "string") return `"skill" names the skill that teaches this stack`;
  if (!["presentation", "infrastructure"].includes(layer)) return `"layer" is "presentation" or "infrastructure"`;
  if (!isListOfText(packages)) return `"packages" is a list of npm packages, or []`;
  if (!isListOfText(kinds) || kinds.length === 0) return `"kinds" lists the file kinds of ${layer}/${name}/`;
  const badFolder = Object.entries(ownFolders).find(([folder, names]) => !`${folder}/`.startsWith("src/") || !isListOfText(names));
  if (badFolder) return `"ownFolders" gives a list of file names for each folder under src/, and "${badFolder[0]}" does not`;
  const notAList = Object.entries({ order, apart, checks }).find(([, value]) => !isListOfText(value));
  if (notAList) return `"${notAList[0]}" is a list of texts`;
  for (const [field, folders] of Object.entries({ order, apart })) {
    const stranger = folders.find((folder) => folder === "src" || !(folder in ownFolders));
    if (stranger) return `"${field}" names ${stranger}, which is not one of its "ownFolders"`;
  }
  if (lint && !existsSync(lint)) return `"lint" names a file with ESLint settings, and ${lint} is not there`;
  if (checks.length > 0 && !checkRunsTheStacks()) return 'nobody runs its "checks": begin the script "check" in package.json with "pnpm run stacks && "';
}

function stacks() {
  if (!existsSync(STACKS)) return [];
  return readdirSync(STACKS).filter((file) => file.endsWith(".json")).map((file) => {
    const stack = { ownFolders: {}, order: [], apart: [], checks: [], ...readJson(`${STACKS}/${file}`), name: basename(file, ".json") };
    const problem = problemWith(stack);
    if (problem) throw new Error(`${STACKS}/${file}: ${problem}`);
    return stack;
  });
}

module.exports = { moduleMap, stacks, pathOfOwnFiles };
