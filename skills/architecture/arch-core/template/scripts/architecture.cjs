// What the project says about itself: which module may use which, and which stacks are connected.
// Both checkers read it here, so a mistake in these files stops them with the name of the file.
const { existsSync, readdirSync, readFileSync } = require("node:fs");
const { basename } = require("node:path");

const MODULES = "src/modules";
const MODULE_MAP = `${MODULES}/module-map.json`;
const STACKS = "architecture/stacks";
const FIELDS = ["skill", "layer", "packages", "kinds", "ownFolders"];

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

function problemWith({ name, skill, layer, packages, kinds, ownFolders, ...others }) {
  const unknown = Object.keys(others)[0];
  if (unknown) return `"${unknown}" is not a field. The fields are ${FIELDS.join(", ")}`;
  if (["http", "in-memory", "external"].includes(name)) return `"${name}" is a folder of the contract, so a stack cannot use this name`;
  if (typeof skill !== "string") return `"skill" names the skill that teaches this stack`;
  if (!["presentation", "infrastructure"].includes(layer)) return `"layer" is "presentation" or "infrastructure"`;
  if (!isListOfText(packages)) return `"packages" is a list of npm packages, or []`;
  if (!isListOfText(kinds) || kinds.length === 0) return `"kinds" lists the file kinds of ${layer}/${name}/`;
  const badFolder = Object.entries(ownFolders).find(([folder, names]) => !folder.startsWith("src/") || !isListOfText(names));
  if (badFolder) return `"ownFolders" gives a list of file names for each folder under src/, and "${badFolder[0]}" does not`;
}

function stacks() {
  if (!existsSync(STACKS)) return [];
  return readdirSync(STACKS).filter((file) => file.endsWith(".json")).map((file) => {
    const stack = { ownFolders: {}, ...readJson(`${STACKS}/${file}`), name: basename(file, ".json") };
    const problem = problemWith(stack);
    if (problem) throw new Error(`${STACKS}/${file}: ${problem}`);
    return stack;
  });
}

module.exports = { moduleMap, stacks };
