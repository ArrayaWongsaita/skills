// The components that are there, read from the code: `pnpm parts`, or `pnpm parts <words>` to look for some.
import { existsSync, readFileSync, readdirSync } from "node:fs";
import ts from "typescript";

const FOLDERS = ["src/shared/blocks", "src/shared/form", "src/features", "src/app"];
const FROM_SHADCN = "src/shared/ui";

/** The code in a folder, without its tests. */
export function filesIn(folder) {
  if (!existsSync(folder)) return [];
  return readdirSync(folder, { recursive: true }).map((name) => `${folder}/${name}`).filter((file) => /(?<!\.spec)\.tsx?$/.test(file)).sort();
}

const sources = new Map();
export function sourceOf(file) {
  if (!sources.has(file)) sources.set(file, ts.createSourceFile(file, readFileSync(file, "utf8"), ts.ScriptTarget.Latest, true));
  return sources.get(file);
}

const has = (node, kindOfModifier) => Boolean(node.modifiers?.some(({ kind }) => kind === kindOfModifier));
export const isExported = (node) => has(node, ts.SyntaxKind.ExportKeyword);
export const isDefault = (node) => has(node, ts.SyntaxKind.DefaultKeyword);
export const docOf = (node) => ts.getJSDocCommentsAndTags(node).map(({ comment }) => comment).filter(Boolean).join(" ").replace(/\s+/g, " ");

/** What stands in the list for `node`: `Section { title, children }`, or `useOpen()` for a hook. */
function callOf({ name, parameters }) {
  if (name.text.startsWith("use")) return `${name.text}(${parameters.map((one) => one.name.getText()).join(", ")})`;
  const [props] = parameters;
  if (!props) return name.text;
  const names = ts.isIdentifier(props.name) ? [`...${props.name.text}`] : props.name.elements.map((one) => `${one.dotDotDotToken ? "..." : ""}${(one.propertyName ?? one.name).getText()}`);
  return `${name.text} { ${names.join(", ")} }`;
}

/** The components and hooks that a file exports by their names, so not the page itself. */
export function partsOf(file) {
  return sourceOf(file)
    .statements.filter((node) => ts.isFunctionDeclaration(node) && isExported(node) && !isDefault(node) && /^([A-Z]|use[A-Z])/.test(node.name?.text ?? ""))
    .map((node) => ({ file, name: node.name.text, call: callOf(node), says: docOf(node) }));
}

function listOf(parts) {
  const folderOf = ({ file }) => file.slice(0, file.lastIndexOf("/"));
  return [...Map.groupBy(parts, folderOf)].map(([folder, those]) => `${folder}/\n${those.map(({ call, says }) => `  ${call}  ${says}`.trimEnd()).join("\n")}`).join("\n\n");
}

function namesFromShadcn() {
  const names = filesIn(FROM_SHADCN).map((file) => file.slice(FROM_SHADCN.length + 1).replace(/\.tsx?$/, ""));
  return `${FROM_SHADCN}/ (made by shadcn; one more comes with \`pnpm exec shadcn add <name>\`)\n  ${names.join(", ")}`;
}

if (import.meta.filename === process.argv[1]) {
  const words = process.argv.slice(2).map((word) => word.toLowerCase());
  const parts = FOLDERS.flatMap(filesIn).flatMap(partsOf);
  const found = parts.filter(({ file, call, says }) => words.every((word) => `${file} ${call} ${says}`.toLowerCase().includes(word)));
  if (words.length === 0) console.log(`${listOf(parts)}\n\n${namesFromShadcn()}`);
  else console.log(listOf(found) || "nothing found: `pnpm parts` shows all");
}
