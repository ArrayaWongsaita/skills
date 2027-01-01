#!/usr/bin/env node
// Asks about places in TypeScript or JavaScript that are often longer or harder to read than their request.
// It does not judge: the writer changes the place, or leaves it when the code is clearer as it is.
//
//   node readable.mjs              the lines that changed since the last commit, without tests
//   node readable.mjs <file ...>   these files as a whole
//
// It uses the `typescript` package of the project.
import { existsSync, readFileSync } from "node:fs";
import { join, relative, resolve } from "node:path";
import { changedLines } from "./changes.mjs";
import { allNodesIn, childrenOf, holds, lineOf } from "./nodes.mjs";
import { parse, stop, ts } from "./typescript.mjs";

const named = process.argv.slice(2);
const linesOf = named.length > 0 ? new Map(named.map((file) => [resolve(file), "all"])) : changedCode();

let found = 0;
for (const [file, lines] of linesOf) {
  const isLookedAt = (line) => lines === "all" || lines.has(line);
  const places = questionsAbout(file, isLookedAt)
    .filter((question) => question.lines.some(isLookedAt))
    .map(({ lines, text }) => ({ line: lines.find(isLookedAt), text }))
    .toSorted((one, other) => one.line - other.line);

  found += places.length;
  if (places.length > 0) console.log(relative(process.cwd(), file));
  for (const [text, same] of Map.groupBy(places, (place) => place.text)) console.log(`  ${same.map((place) => place.line).join(", ")}: ${text}`);
}
console.log(found === 0 ? "nothing to ask about" : `${found} ${found === 1 ? "place" : "places"} to look at`);

function questionsAbout(file, isLookedAt) {
  const source = parse(file, readFileSync(file, "utf8"));
  const nodes = allNodesIn(source);
  const functions = nodes.map(namedFunction).filter(Boolean);
  const given = namesGivenOut(nodes);
  const names = nodes.filter((node) => ts.isIdentifier(node) || ts.isPrivateIdentifier(node)).map((node) => node.text);
  const isNeededOnce = (name) => !given.has(name) && names.filter((one) => one === name).length === 2;
  const asyncOnes = new Set(functions.filter(isAsync).map(({ name }) => name));
  const helpers = functions.filter(({ name, isExported }) => !isExported && isNeededOnce(name));
  const ask = (text) => (node) => ({ lines: [lineOf(node)], text: text(node) });

  return [
    ...nodes.filter(isLetThatIsSetAgain).map(ask((list) => `let ${nameOf(list)}: can a function that returns early, or a table, give this value at once?`)),
    ...nodes.filter(isBestOfALoop).map(ask((list) => `let ${nameOf(list)}: the smallest or the largest of a list, found step by step. Can \`list.toSorted(…)[0]\` or \`Math.max(…)\` give it at once?`)),
    ...nodes.filter(hasThreeCases).map(ask(() => "three or more cases in `? :`: a table, or a function that returns early?")),
    ...nodes.filter(isChoiceInCalculation).map(ask((choice) => `a choice inside a calculation: ${short(choice)}. Give the choice a name and a line of its own?`)),
    ...nodes.filter(isTurnedRound).map(ask((not) => `not of a whole expression: ${short(not)}. Give what it asks a name, on the line before?`)),
    ...nodes.filter(countsTime).map(ask((where) => `counts time inside a condition: ${short(conditionOf(where))}. Give the count a name with its unit, such as daysToStart?`)),
    ...nodes.filter((node) => isMissedByCatch(node, asyncOnes)).map(ask(({ expression }) => `${short(expression)} is returned without await, so the catch around it does not see it fail. Is that meant?`)),
    ...nodes.filter(platformHas).map(ask((byHand) => `the platform has this: ${platformHas(byHand)}`)),
    ...nodes.filter(isNumberOfThisFile).filter((number) => isNeededOnce(number.name.text)).map(ask((number) => `${short(number)}: needed once. Can the number stand in its line?`)),
    ...helpers.filter(isOneLine).map(({ name, node }) => ask(() => `${name}: one line that is needed once. Does the line that calls it say it just as well with the body in it?`)(node)),
    ...helpers.filter(({ parameters }) => parameters > 4).map(({ name, node, parameters }) => ask(() => `${name}: ${parameters} values are handed to it. Is it cut in the wrong place?`)(node)),
    ...functions.filter(isLongStory).map(({ name, node }) => ask(() => `${name}: ${ownLengthOf(node)} lines. Which part of it is a story of its own?`)(node)),
    ...repeatsAmong(nodes.filter((node) => isLogic(node) || isChain(node))),
    ...aboutComments(commentLines(nodes, source).filter(isLookedAt)),
  ];
}

// What the questions look for

/** Not a count that a loop keeps, and not a memory that an inner function changes. */
function isLetThatIsSetAgain(node) {
  if (!ts.isVariableDeclarationList(node) || !(node.flags & ts.NodeFlags.Let) || ts.isForStatement(node.parent)) return false;
  const isSetIn = (part) => {
    if (ts.isFunctionLike(part) || ts.isIterationStatement(part, false)) return false;
    return isSetting(part, nameOf(node)) || childrenOf(part).some(isSetIn);
  };
  return childrenOf(node.parent.parent).some(isSetIn);
}

/** `if (!oldest || bike.since < oldest.since) oldest = bike;` in a loop. */
function isBestOfALoop(node) {
  if (!ts.isVariableDeclarationList(node) || !(node.flags & ts.NodeFlags.Let) || ts.isForStatement(node.parent)) return false;
  const loops = childrenOf(node.parent.parent).filter((beside) => ts.isIterationStatement(beside, false));
  return loops.flatMap(allNodesIn).some((inner) => ts.isIfStatement(inner) && keepsTheBest(inner, nameOf(node)));
}

/** What is set is one of the two things that were compared. */
function keepsTheBest({ expression, thenStatement }, name) {
  const set = allNodesIn(thenStatement).find((inner) => isSetting(inner, name) && inner.operatorToken.getText() === "=");
  const comparisons = allNodesIn(expression).filter((inner) => ts.isBinaryExpression(inner) && ["<", ">", "<=", ">="].includes(inner.operatorToken.getText()));
  return set !== undefined && comparisons.flatMap(({ left, right }) => [[left, right], [right, left]]).some(([best, other]) => namesIn(best).has(name) && !namesIn(set.right).isDisjointFrom(namesIn(other)));
}

function namesIn(node) {
  return new Set(allNodesIn(node).filter(ts.isIdentifier).map((name) => name.getText()));
}

function isSetting(node, name) {
  const { FirstAssignment, LastAssignment } = ts.SyntaxKind;
  if (!ts.isBinaryExpression(node) || node.left.getText() !== name) return false;
  return node.operatorToken.kind >= FirstAssignment && node.operatorToken.kind <= LastAssignment;
}

function hasThreeCases(node) {
  return ts.isConditionalExpression(node) && !ts.isConditionalExpression(node.parent) && depthOfChoices(node) > 1;
}

function depthOfChoices(node) {
  if (ts.isParenthesizedExpression(node)) return depthOfChoices(node.expression);
  return ts.isConditionalExpression(node) ? 1 + Math.max(depthOfChoices(node.whenTrue), depthOfChoices(node.whenFalse)) : 0;
}

function isChoiceInCalculation(node) {
  if (!ts.isConditionalExpression(node)) return false;
  let around = node.parent;
  while (ts.isParenthesizedExpression(around)) around = around.parent;
  const isSum = ts.isBinaryExpression(around) && ["+", "-", "*", "/"].includes(around.operatorToken.getText());
  const isMath = ts.isCallExpression(around) && around.expression.getText().startsWith("Math.");
  return isSum || isMath;
}

/** `!(await …)` and `!(… && …)`, which a reader has to turn round in the head. `!(hours > 0)` also refuses what is no number. */
function isTurnedRound(node) {
  if (!ts.isPrefixUnaryExpression(node) || node.operator !== ts.SyntaxKind.ExclamationToken) return false;
  return ts.isParenthesizedExpression(node.operand) && (ts.isAwaitExpression(node.operand.expression) || isLogic(node.operand.expression));
}

function countsTime(node) {
  return conditionOf(node) !== undefined && /\b60 ?\* ?60\b|\b86_?400|\b3_?600/.test(conditionOf(node).getText());
}

function conditionOf(node) {
  if (ts.isIfStatement(node)) return node.expression;
  return ts.isConditionalExpression(node) ? node.condition : undefined;
}

/** `return book(…)` in a `try`: the function has ended by the time `book` fails. */
function isMissedByCatch(node, asyncOnes) {
  if (!ts.isReturnStatement(node) || !node.expression || !ts.isCallExpression(node.expression)) return false;
  return asyncOnes.has(node.expression.expression.getText()) && isInTryWithCatch(node);
}

function isInTryWithCatch(node) {
  if (ts.isSourceFile(node) || ts.isFunctionLike(node)) return false;
  const isTried = ts.isTryStatement(node.parent) && node.parent.tryBlock === node;
  return (isTried && node.parent.catchClause !== undefined) || isInTryWithCatch(node.parent);
}

function platformHas(node) {
  if (/^new Response\(\s*JSON\.stringify\(/.test(node.getText()) && ts.isNewExpression(node)) return "Response.json(value, { status })";
  if (/^\[\.\.\.[\w.]+\]\.sort\(/.test(node.getText()) && ts.isCallExpression(node)) return "list.toSorted(…)";
  return undefined;
}

function isNumberOfThisFile(node) {
  if (!ts.isVariableDeclaration(node) || !ts.isIdentifier(node.name) || !ts.isSourceFile(node.parent.parent.parent)) return false;
  return node.initializer !== undefined && ts.isNumericLiteral(node.initializer) && !isExported(node.parent.parent);
}

function isOneLine({ node, body }) {
  const isOneStep = !ts.isBlock(body) || (body.statements.length === 1 && ts.isReturnStatement(body.statements[0]));
  return isOneStep && lengthOf(body) <= 3 && !isInFunction(node) && !holdsElements(node) && !isMachinery(body);
}

/** Counts days, rounds, adds up or takes a text apart: how, not what. Such a body stands well behind a name. */
function isMachinery(body) {
  return /\bnew Date\b|\.getTime\(|\bMath\.|\.reduce\(|\bJSON\.|\bIntl\.|\.toFixed\(|\.slice\(|\.split\(|\.replace\(|\.match\(|\.test\(/.test(body.getText());
}

function isLongStory({ node }) {
  return ownLengthOf(node) > 40 && !holdsElements(node);
}

/** Without the functions that stand inside it: each of them tells a story of its own. */
function ownLengthOf(node) {
  const linesInside = (part) => childrenOf(part).map((child) => (namedFunction(child) ? lengthOf(child) : linesInside(child))).reduce((sum, lines) => sum + lines, 0);
  return lengthOf(node) - linesInside(node);
}

function holdsElements(node) {
  return allNodesIn(node).some((inner) => ts.isJsxElement(inner) || ts.isJsxSelfClosingElement(inner) || ts.isJsxFragment(inner));
}

/** The same thought twice, when it is long. A shorter one counts from the third time on, and only one name may differ. */
function repeatsAmong(thoughts) {
  const told = [];
  const isTold = (node) => told.some((other) => holds(other, node));
  const likeIt = (node, isAlike) => thoughts.filter((other) => other === node || (!isTold(other) && !holds(node, other) && !holds(other, node) && isAlike(node, other)));

  return thoughts.flatMap((node) => {
    if (isTold(node)) return [];
    const nearly = node.getText().length > 45 ? likeIt(node, (one, other) => likeness(one, other) >= 0.8) : [];
    const exceptOneName = node.getText().length > 25 ? likeIt(node, differInOneName) : [];
    const alike = [nearly, exceptOneName].find((group, index) => group.length > index + 1);
    if (!alike) return [];

    told.push(...alike);
    const lines = alike.map(lineOf);
    return [{ lines, text: `said ${alike.length} times, or nearly (lines ${lines.join(", ")}): ${short(node)}` }];
  });
}

function isLogic(node) {
  return ts.isBinaryExpression(node) && ["&&", "||"].includes(node.operatorToken.getText());
}

/** `Map.groupBy(entries, (entry) => entry.project)` says only by what it groups: another list of groups is another thought. */
function isChain(node) {
  const step = ts.isCallExpression(node) && [...node.arguments].find(ts.isArrowFunction);
  if (!step) return false;

  const onlyNamesAField = node.expression.getText().endsWith(".groupBy") && ts.isPropertyAccessExpression(step.body);
  return !onlyNamesAField;
}

/** The share of words and signs that two expressions have in common. A condition and its opposite cannot be said once. */
function likeness(one, other) {
  const [mine, theirs] = [new Set(wordsOf(one)), new Set(wordsOf(other))];
  if (["===", "!=="].some((sign) => mine.has(sign) !== theirs.has(sign))) return 0;
  const shared = [...mine].filter((word) => theirs.has(word)).length;
  return shared / (mine.size + theirs.size - shared);
}

function differInOneName(one, other) {
  const [mine, theirs] = [wordsOf(one), wordsOf(other)];
  const different = mine.filter((word, index) => word !== theirs[index]);
  return mine.length === theirs.length && different.length <= 1 && different.every((word) => /^\w+$/.test(word));
}

function wordsOf(node) {
  return node.getText().match(/\w+|[^\w\s]+/g);
}

/** One or two may well give a reason. */
function aboutComments(lines) {
  if (lines.length < 3) return [];
  return lines.map((line) => ({ lines: [line], text: `${lines.length} comments: do they give reasons, or say what the code says already?` }));
}

/** The first line of each comment: several lines of `//` below each other are one. */
function commentLines(nodes, source) {
  const comments = nodes.flatMap((node) => ts.getLeadingCommentRanges(source.text, node.getFullStart()) ?? []);
  const forPeople = comments.filter(({ pos }) => !/^[/*\s]*(@|eslint|prettier|ts-|biome|c8|v8|istanbul|#|!)/.test(source.text.slice(pos, pos + 80)));
  const lines = new Set(forPeople.map(({ pos }) => source.getLineAndCharacterOfPosition(pos).line + 1));
  return [...lines].filter((line) => !lines.has(line - 1));
}

// Around the code

/** `function name() {}`, `const name = () => {}`, and a method or a function in an object or a class. */
function namedFunction(node) {
  const isDeclared = (ts.isFunctionDeclaration(node) || ts.isMethodDeclaration(node)) && node.name && node.body;
  const isNamed = ts.isVariableDeclaration(node) || ts.isPropertyAssignment(node) || ts.isPropertyDeclaration(node);
  const value = isDeclared ? node : isNamed && node.initializer;
  if (!value || !ts.isFunctionLike(value)) return undefined;
  return { name: node.name.getText(), node, body: value.body, parameters: value.parameters.length, isExported: isGivenOut(node) };
}

function isAsync({ body }) {
  return Boolean(body.parent.modifiers?.some((one) => one.kind === ts.SyntaxKind.AsyncKeyword));
}

function isGivenOut(node) {
  if (ts.isFunctionDeclaration(node)) return isExported(node);
  if (ts.isVariableDeclaration(node)) return isExported(node.parent.parent);
  return !ts.isPrivateIdentifier(node.name) && !node.modifiers?.some((one) => one.kind === ts.SyntaxKind.PrivateKeyword);
}

function isExported(statement) {
  return Boolean(statement.modifiers?.some((one) => one.kind === ts.SyntaxKind.ExportKeyword));
}

/** The names in `export { … }`, `export default …` and `module.exports = …`. */
function namesGivenOut(nodes) {
  const isGivingOut = (node) => ts.isExportDeclaration(node) || ts.isExportAssignment(node)
    || (ts.isBinaryExpression(node) && node.operatorToken.getText() === "=" && /^(module\.)?exports\b/.test(node.left.getText()));
  return new Set(nodes.filter(isGivingOut).flatMap(allNodesIn).filter((node) => ts.isIdentifier(node)).map((node) => node.text));
}

function isInFunction(node) {
  return !ts.isSourceFile(node) && (ts.isFunctionLike(node.parent) || isInFunction(node.parent));
}

function nameOf(list) {
  return list.declarations[0].name.getText();
}

function short(node) {
  const text = node.getText().replace(/\s+/g, " ");
  return text.length > 70 ? `${text.slice(0, 67)}…` : text;
}

function lengthOf(node) {
  return node.getText().split("\n").length;
}

// Around the project

/** The changed files with code, without tests and without the core of an architecture project: its own `pnpm check` looks at that. */
function changedCode() {
  const changes = changedLines() ?? stop("this is no git repository with a commit: name the files to look at");
  const isCode = (file) => /(?<!\.d|\.test|\.spec)\.[cm]?[jt]sx?$/.test(file) && existsSync(file);
  return new Map([...changes].filter(([file]) => isCode(file) && !isInTheCore(file)));
}

function isInTheCore(file) {
  const [root, inside] = file.split(/\/(?=src\/)/);
  return /\/(domain|application)\/[^/]+$/.test(inside ?? "") && existsSync(join(root, "docs/architecture/contract.md"));
}
