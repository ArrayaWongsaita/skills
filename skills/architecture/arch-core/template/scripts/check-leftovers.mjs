// What nobody needs in domain/ and application/: an export that no other file uses, a step that only one file uses, and a function that stands twice in one module.
// A module is looked at once it has its door: until then its rules wait for the use cases.
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { basename, dirname, join } from "node:path/posix";
import ts from "typescript";

const CORE = /^src\/modules\/[^/]+\/(domain|application)\//;
const TEST = /^test\/|\.(spec|examples)\.tsx?$/;
const SHORTEST_COPY = 25;

function filesIn(folder) {
  if (!existsSync(folder)) return [];
  return readdirSync(folder, { recursive: true }).map((name) => `${folder}/${name}`).filter((file) => /(?<!\.d)\.tsx?$/.test(file));
}

const sources = new Map([...filesIn("src"), ...filesIn("test")].sort().map((file) => [file, ts.createSourceFile(file, readFileSync(file, "utf8"), ts.ScriptTarget.Latest, true)]));

function fileBehind(specifier, importer) {
  const path = specifier.startsWith("#") ? specifier.replace("#", "src/") : join(dirname(importer), specifier);
  return [`${path}.ts`, `${path}.tsx`].find((file) => sources.has(file));
}

const usedBy = { program: new Set(), tests: new Set() };
const usersOfStep = new Map([...sources.keys()].filter((file) => file.endsWith(".step.ts")).map((file) => [file, new Set()]));
for (const [importer, { statements }] of sources) {
  for (const { moduleSpecifier, importClause, exportClause } of statements) {
    if (!moduleSpecifier) continue;
    const names = (importClause?.namedBindings ?? exportClause)?.elements?.map(({ name, propertyName = name }) => propertyName.text) ?? ["*"];
    const users = TEST.test(importer) ? usedBy.tests : usedBy.program;
    const file = fileBehind(moduleSpecifier.text, importer);
    for (const name of names) users.add(`${file} ${name}`);
    if (!TEST.test(importer)) usersOfStep.get(file)?.add(importer);
  }
}
const uses = (users, file, name) => users.has(`${file} ${name}`) || users.has(`${file} *`);

function exportedNames(node) {
  if (!node.modifiers?.some(({ kind }) => kind === ts.SyntaxKind.ExportKeyword)) return [];
  return ts.isVariableStatement(node) ? node.declarationList.declarations.map(({ name }) => name.text) : [node.name.text];
}

function problemWithExport(file, name, node) {
  if (uses(usedBy.program, file, name)) return [];
  const isUsedHere = sources.get(file).text.split(new RegExp(`\\b${name}\\b`)).length > 2;
  if (isUsedHere) return ts.isTypeAliasDeclaration(node) ? [] : [`${file}: no other file uses "${name}": take its export away`];
  return [`${file}: ${uses(usedBy.tests, file, name) ? `only a test uses "${name}": delete both` : `nothing uses "${name}": delete it`}`];
}

function problemWithStep(file) {
  const users = [...(usersOfStep.get(file) ?? [])];
  return users.length === 1 ? [`${file}: only ${basename(users[0])} uses this step: write it there`] : [];
}

/** The constants of a file, each with its value: the same text with another limit is no copy. */
const constantsIn = (file) => new Map(sources.get(file).statements.filter(ts.isVariableStatement).flatMap(({ declarationList }) => declarationList.declarations.map((one) => [one.name.text, one.getText()])));

const firstWith = new Map();

function problemWithCopy(file, node) {
  if (!ts.isFunctionDeclaration(node)) return [];
  const parameters = node.parameters.flatMap(({ name }) => name.elements?.map((one) => one.name.text) ?? [name.text]);
  const body = parameters.reduce((text, name, index) => text.replace(new RegExp(`(?<![.\\w])${name}\\b(?!:)`, "g"), () => `#${index}`), node.body.getText().replace(/\s+/g, " "));
  if (body.length < SHORTEST_COPY) return [];
  const constants = constantsIn(file);
  const key = [moduleOf(file), ...node.parameters.map(({ type }) => type?.getText()), body.replace(/(?<![.\w])\w+/g, (word) => constants.get(word) ?? word)].join(" ");
  const first = firstWith.get(key);
  if (first) return [`${file}: "${node.name.text}" does the same as "${first.name}" in ${basename(first.file)}: keep one of them, in the file of the thing that it asks about`];
  firstWith.set(key, { file, name: node.name.text });
  return [];
}

const moduleOf = (file) => file.split("/").slice(0, 3).join("/");
const hasDoor = (file) => sources.has(`${moduleOf(file)}/${basename(moduleOf(file))}.public-api.ts`);

const problems = [...sources].filter(([file]) => CORE.test(file) && !TEST.test(file) && hasDoor(file)).flatMap(([file, { statements }]) => [
  ...problemWithStep(file),
  ...statements.flatMap((node) => [...exportedNames(node).flatMap((name) => problemWithExport(file, name, node)), ...problemWithCopy(file, node)]),
]);
if (problems.length > 0) {
  console.error(problems.join("\n"));
  process.exitCode = 1;
} else console.log("nothing left over");
