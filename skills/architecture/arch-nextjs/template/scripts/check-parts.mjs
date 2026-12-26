// What the compiler does not see about components: made by hand although it is there, made twice, or used by nobody.
// An older project has its old ones: `--since main` names only what stands in a file that was changed since then.
import { execFileSync } from "node:child_process";
import { basename } from "node:path";
import { parseArgs } from "node:util";
import ts from "typescript";
import { filesIn, isDefault, isExported, partsOf, sourceOf } from "./parts.mjs";

/** With `--relative`, because the project can be a folder of a larger repository. */
function filesChangedSince(commit) {
  const git = (...words) => execFileSync("git", [...words, "-z"], { encoding: "utf8" }).split("\0");
  return new Set([...git("diff", "--name-only", "--relative", "--merge-base", commit), ...git("ls-files", "--others", "--exclude-standard")]);
}

const { since } = parseArgs({ options: { since: { type: "string" } } }).values;
const changed = since && filesChangedSince(since);
const isCounted = (file) => !changed || changed.has(file);

const PAGES = filesIn("src/app");
const FEATURES = filesIn("src/features");
const SHARED = [...filesIn("src/shared/blocks"), ...filesIn("src/shared/form")];
const ELSEWHERE = ["src/shared", "src/hosts", "src/api"].flatMap(filesIn);
const HAND_MADE = {
  button: "Button of #shared/ui/button",
  input: "a field of #shared/form, or Input of #shared/ui/input",
  select: "SelectField of #shared/form, or NativeSelect of #shared/ui/native-select",
  textarea: "TextAreaField of #shared/form",
  form: "Form of #shared/form/form, ActionButton of #shared/blocks/action-button for a single button, or Form of next/form for a search",
  table: "Table of #shared/ui/table",
  dialog: "FormDialog or ConfirmDialog of #shared/blocks",
  h1: "PageHeader of #shared/blocks/page-header",
  dl: "Facts of #shared/blocks/facts",
};
const OVERLAY = /^#shared\/ui\/(dialog|alert-dialog|sheet|drawer)$/;
const ALIKE = 0.7;
const SHORTEST = 80;

const problems = [];
const say = (file, node, text) => problems.push(`${file}:${node.getSourceFile().getLineAndCharacterOfPosition(node.getStart()).line + 1}: ${text}`);

function visit(node, look) {
  look(node);
  ts.forEachChild(node, (child) => visit(child, look));
}

/** What stands above it, in any kind of comment. */
const aboveOf = (node) => node.getFullText().slice(0, node.getLeadingTriviaWidth());

// 1. Made by hand, or put together a second time
function hasNoType({ attributes }) {
  const names = attributes.properties.map((one) => one.name?.getText() ?? "...");
  return names.includes("onClick") && !names.some((name) => ["type", "asChild", "..."].includes(name));
}
for (const file of [...PAGES, ...FEATURES, ...SHARED]) {
  visit(sourceOf(file), (node) => {
    const tag = ts.isJsxOpeningLikeElement(node) && node.tagName.getText();
    if (tag === "Button" && hasNoType(node)) say(file, node, 'write <Button type="button" …>. Without it, Enter in a form presses this button');
    if (SHARED.includes(file)) return;
    if (HAND_MADE[tag]) say(file, node, `<${tag}> by hand. Use ${HAND_MADE[tag]}`);
    if (ts.isCallExpression(node) && node.expression.getText() === "useForm") say(file, node, "use useActionForm of #shared/form/use-action-form");
    if (ts.isImportDeclaration(node) && OVERLAY.test(node.moduleSpecifier.text)) say(file, node, "use FormDialog or ConfirmDialog of #shared/blocks. For another kind, make one there that every feature can use");
  });
}

const inTheAddress = (file, name) => (name === "params" ? file.match(/\[(?:\.\.\.)?(\w+)\](?!.*\[)/)?.[1] : undefined) ?? "words";
for (const file of PAGES) {
  visit(sourceOf(file), (node) => {
    const name = ts.isJsxAttribute(node) && node.name.getText();
    if (name !== "params" && name !== "searchParams") return;
    const [part, value] = [node.parent.parent.tagName.getText(), inTheAddress(file, name)];
    say(file, node, `only a page reads the address. Hand on what stands in it: {${name}.then(({ ${value} }) => <${part} ${value}={${value}} />)}`);
  });
}

// 2. An action that forgets to ask who calls it, or to look at what comes in
const isType = (node) => ts.isTypeAliasDeclaration(node) || ts.isInterfaceDeclaration(node);
const valuesOf = (node) => (ts.isVariableStatement(node) ? node.declarationList.declarations.map(({ initializer }) => initializer ?? node) : [node]);
const isMadeAction = (value) => ts.isCallExpression(value) && /Action$/.test(value.expression.getText());
for (const file of [...PAGES, ...FEATURES, ...ELSEWHERE]) {
  if (file.endsWith(".actions.ts")) {
    for (const node of sourceOf(file).statements.filter((one) => ts.isExportAssignment(one) || (isExported(one) && !isType(one)))) {
      if (!valuesOf(node).every(isMadeAction)) say(file, node, "make it with signedInAction(schema, …) of the host, or with openAction(schema, …) when everybody may call it");
    }
  } else {
    visit(sourceOf(file), (node) => {
      if (ts.isExpressionStatement(node) && ts.isStringLiteral(node.expression) && node.expression.text === "use server") say(file, node, "an action stands in the <subject>.actions.ts of its feature");
    });
  }
}

// 3. A query that forgets to ask who looks, and data that comes past the queries. A route.ts is for other programs, and asks in its own way
for (const file of [...PAGES, ...FEATURES].filter((name) => name.endsWith(".queries.ts"))) {
  for (const node of sourceOf(file).statements.filter((one) => isExported(one) && (ts.isFunctionDeclaration(one) || ts.isVariableStatement(one)))) {
    const name = node.name?.text ?? node.declarationList.declarations[0].name.getText();
    const asks = /\bsignedIn\w*\(/.test(node.getText());
    if (!asks && !/\b(every|any)(body|one)\b/i.test(aboveOf(node))) say(file, node, `${name}: ask who is signed in, or say above it why everybody may see this`);
  }
}
function valuesFrom({ importClause }) {
  if (!importClause || importClause.isTypeOnly) return [];
  const { name, namedBindings } = importClause;
  const several = namedBindings && ts.isNamedImports(namedBindings) ? namedBindings.elements.filter((one) => !one.isTypeOnly).map((one) => one.propertyName ?? one.name) : [namedBindings?.name];
  return [name, ...several].filter(Boolean).map(({ text }) => text);
}
for (const file of [...PAGES, ...FEATURES].filter((name) => !/\.(queries|actions)\.ts$|\/route\.ts$/.test(name))) {
  for (const node of sourceOf(file).statements.filter((one) => ts.isImportDeclaration(one) && /^#hosts\/|\/hosts\//.test(one.moduleSpecifier.text))) {
    for (const name of valuesFrom(node).filter((one) => !one.startsWith("signedIn"))) say(file, node, `ask ${name} in a <subject>.queries.ts or <subject>.actions.ts, which have to ask who is signed in. Only what says who that is may be asked here, and its name begins with \`signedIn\``);
  }
}

// 4. Written in another way than the rest. A page has to be the default export, everything else is found by its name
const isWrapped = (value) => ts.isCallExpression(value) && /(^|\.)(memo|forwardRef)$/.test(value.expression.getText());
for (const file of [...PAGES, ...FEATURES, ...SHARED].filter((name) => name.endsWith(".tsx"))) {
  for (const node of sourceOf(file).statements) {
    for (const { name, initializer } of ts.isVariableStatement(node) ? node.declarationList.declarations : []) {
      const isFunction = initializer && (ts.isArrowFunction(initializer) || ts.isFunctionExpression(initializer) || isWrapped(initializer));
      if (isFunction && /^[A-Z]/.test(name.getText())) say(file, node, `write it as \`function ${name.getText()}(…)\``);
    }
    if (PAGES.includes(file) || !(isDefault(node) || ts.isExportAssignment(node))) continue;
    const name = node.name?.text ?? (node.expression && ts.isIdentifier(node.expression) ? node.expression.text : "<Name>");
    say(file, node, `export it by its name: \`export function ${name}(…)\``);
  }
}

// 5. Nobody can find it, or nobody uses it
const everything = [...PAGES, ...FEATURES, ...SHARED];
for (const file of everything.filter((name) => !name.endsWith("/route.ts"))) {
  for (const node of sourceOf(file).statements.filter(ts.isExportDeclaration)) say(file, node, "export it where it is written, and import it from there");
}
const used = new Set();
const loadedLater = new Set();
for (const file of everything) {
  visit(sourceOf(file), (node) => {
    if (ts.isImportSpecifier(node)) used.add((node.propertyName ?? node.name).text);
    if (ts.isCallExpression(node) && node.expression.kind === ts.SyntaxKind.ImportKeyword) loadedLater.add(basename(node.arguments[0].text ?? ""));
  });
}
for (const { file, name, says } of SHARED.flatMap(partsOf)) if (!says) problems.push(`${file}: say in a comment /** … */ above ${name} when to use it: \`pnpm parts\` shows it`);
for (const { file, name } of FEATURES.flatMap(partsOf)) {
  if (!used.has(name) && !loadedLater.has(basename(file).replace(/\.tsx?$/, ""))) problems.push(`${file}: no other file uses ${name}: delete it, or take the word \`export\` away when its own file uses it`);
}

// 6. Made twice. A page is a list of sections, so two of them look alike and stay as they are
function piecesOf(node) {
  const words = node.getText().match(/[\w$]+|[^\s\w]/g) ?? [];
  return { size: words.length, pieces: new Set(words.slice(4).map((_, place) => words.slice(place, place + 5).join(" "))) };
}
const isComponent = (node) => ts.isFunctionDeclaration(node) && /^[A-Z]/.test(node.name?.text ?? "");
const isPage = ({ file, node }) => PAGES.includes(file) && isDefault(node);
/** Somebody looked at both, and says above one of them why the other one is not enough. */
const areToldApart = (one, other) => [[one, other], [other, one]].some(([{ node }, { node: { name } }]) => new RegExp(`\\b${name.text}\\b`).test(aboveOf(node)));
// The later one of two is named: a page before a feature, a feature before a shared part, and what was changed before what was there.
const components = [...SHARED, ...FEATURES, ...PAGES]
  .flatMap((file) => sourceOf(file).statements.filter(isComponent).map((node) => ({ file, node, ...piecesOf(node) })))
  .filter(({ size }) => size >= SHORTEST)
  .sort((one, other) => isCounted(one.file) - isCounted(other.file));
components.forEach((one, place) => {
  for (const other of components.slice(place + 1)) {
    if ((isPage(one) && isPage(other)) || areToldApart(one, other)) continue;
    const both = [...one.pieces].filter((piece) => other.pieces.has(piece)).length;
    const share = both / Math.min(one.pieces.size, other.pieces.size);
    if (share >= ALIKE) say(other.file, other.node, `${other.node.name.text} is ${Math.round(share * 100)}% the same as ${one.node.name.text} in ${one.file}. Make one of them, with props or \`children\` for what differs. When they change for different reasons, say why above ${other.node.name.text}, with the name ${one.node.name.text}`);
  }
});

const counted = problems.filter((problem) => isCounted(problem.split(":")[0]));
if (counted.length > 0) {
  console.error(counted.join("\n"));
  process.exitCode = 1;
} else console.log("components ok");
