#!/usr/bin/env node
// Puts the request and the code side by side: each sentence, the code that does it, and what came out when it was called.
// It runs the calls and looks the code up, so nothing in it is told from memory. Then it asks about what is open.
//
//   node side-by-side.mjs <file with the sentences> <file with code ...>
//
//   export default [
//     ["The sentence of the request.", "a piece of its line", () => cancel(1), () => { day = 13; return cancel(2); }],
//     ["A sentence that two lines do.", ["a piece of the one", "a piece of the other"]],
//     ["A sentence whose code is not written yet.", () => cancel(1)],
//   ];
import { readFileSync } from "node:fs";
import { basename, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { inspect } from "node:util";
import { changedLines } from "./changes.mjs";
import "./import-hooks.mjs";
import { allNodesIn, childrenOf, holds, lastLineOf, lineOf } from "./nodes.mjs";
import { asShortAsItCanBe, inLines, inOneLine, shortened, textOf } from "./texts.mjs";
import { parse, stop, ts } from "./typescript.mjs";

const [sentencesFile, ...files] = process.argv.slice(2);
if (files.length === 0) stop("node side-by-side.mjs <file with the sentences> <file with code ...>");
const sources = files.map(sourceOf);
const functions = functionsIn(sources);
const changes = changedLines();

const longTexts = new Set();
Date.prototype[inspect.custom] = function () { return asShortAsItCanBe(this); };

const rows = [];
for (const { sentence, pieces, calls } of await rowsIn(sentencesFile)) {
  const tried = [];
  for (const { steps, run } of calls) tried.push({ steps, call: inLines(steps), ...(await outcomeOf(steps, run)) });
  rows.push({ sentence, code: pieces.map((piece) => ({ piece, places: placesOf(piece, tried) })), tried });
}

const paragraphs = rows.map(({ sentence, code, tried }) => [
  sentence,
  ...linesOfCode(code),
  ...tried.flatMap((one, index) => linesOfCall(one, tried[index - 1]?.steps)),
].join("\n"));
const used = usedByCalls();
if (used.length > 0) paragraphs.unshift(["The calls use:", ...used].join("\n  "));
const open = decisionsWithoutSentence();
if (open.length > 0) paragraphs.push(`No sentence names what these lines decide: ${open.join(", ")}`);
console.log(["```text", paragraphs.join("\n\n").replace(/ +$/gm, ""), "```"].join("\n"));

const callable = namesToCall();
const silent = functionsThatGiveNothing();
const withoutLine = rows.filter(({ code }) => code.length === 0);
const openLimits = limitsTriedOnOneSide();
const questions = rows.flatMap(questionsAbout);
if (withoutLine.length > 0) questions.push(`${withoutLine.length === 1 ? "1 sentence has" : `${withoutLine.length} sentences have`} no line yet, such as "${withoutLine[0].sentence}": put a piece of its line behind each.`);
if (silent.length > 0) questions.push(`${silent.map(asCode).join(" and ")} ${silent.length === 1 ? "gives nothing back. Does the request say that it gives something?" : "give nothing back. Does the request say that they give something?"}`);
if (questions.length > 0) console.log(["", "To look at:", ...questions.map((question) => `- ${question}`)].join("\n"));
process.exit(0);

function sourceOf(file) {
  return parse(file, readFileSync(file, "utf8"));
}

async function rowsIn(file) {
  const rows = await import(pathToFileURL(resolve(file)).href).then((module) => module.default).catch((error) => {
    stop(`${file} cannot run: ${error.message}\nWhen the code needs more than Node, such as a browser, write the block by hand.`);
  });
  if (!rows) stop(`${file} has no sentences: export default [["The sentence.", "a piece of its line", () => cancel(1)]];`);

  const inFile = childrenOf(sourceOf(file)).find(ts.isExportAssignment)?.expression.elements ?? [];
  return rows.map(([sentence, ...rest], index) => {
    const pieces = rest.flat().filter((one) => typeof one === "string");
    const calls = rest.filter((one) => typeof one === "function");
    const written = writtenIn(inFile.length === rows.length ? inFile[index] : undefined, calls);
    return { sentence, pieces, calls: calls.map((run, position) => ({ run, steps: stepsOf(written[position]) })) };
  });
}

/** The calls as they stand in the row, or as Node sees them when the file computes its rows. */
function writtenIn(row, calls) {
  const own = row?.elements?.slice(-calls.length) ?? [];
  return own.length === calls.length ? own.map((call) => call.getText()) : calls.map(String);
}

// The calls. The reader has no file with the sentences, so the block shows what stands in it.

/** `async () => { day = 13; return (await openShop()).cancel(2); }` reads `day = 13; openShop().cancel(2)`. A helper that is the whole call shows its own steps. */
function stepsOf(call) {
  const { body } = parse(sentencesFile, `(${call})`).statements[0].expression.expression;
  const steps = body ? stepsIn(body) : [`${call}()`];
  const helper = functionsIn([sourceOf(sentencesFile)]).find(({ name, node }) => node.body && steps.join() === `${name}()`);
  const inside = helper ? stepsIn(helper.node.body) : steps;
  return inside.length > 6 ? steps : inside;
}

function stepsIn(body) {
  const steps = ts.isBlock(body) ? [...body.statements] : [body];
  return steps.map((step) => textOf((ts.isReturnStatement(step) && step.expression) || step));
}

/** A call that ends with a list of things, `[order, mails.length]`, has a line for each of them. */
function linesOfCall({ steps, things, gave, isThrown }, before) {
  const texts = [inLines(withoutSameStart([...steps.slice(0, -1), things[0]], before)), ...things.slice(1)];
  return texts.map((text, index) => `      ${text}  →  ${isThrown ? "throws " : ""}${gave[index] ?? "nothing"}`);
}

/** `…` stands for the steps that the call above it began with too. */
function withoutSameStart(steps, before = []) {
  const firstOther = steps.findIndex((step, index) => step !== before[index]);
  return steps.slice(0, firstOther).join("; ").length > 40 ? ["…", ...steps.slice(firstOther)] : steps;
}

/** What the calls name from the file with the sentences, and what is named there in turn: nobody can check a price without it. */
function usedByCalls() {
  const declared = childrenOf(sourceOf(sentencesFile)).filter((node) => ts.isFunctionDeclaration(node) || hasValue(node));
  const used = new Set();
  const lookUp = (text) => {
    for (const one of declared.filter((one) => !used.has(one) && namesOf(one).some((name) => new RegExp(`(?<!\\w|[^.]\\.)${name}\\b`).test(text)))) {
      used.add(one);
      lookUp(inShortForm(one));
    }
  };

  for (const { call } of rows.flatMap(({ tried }) => tried)) lookUp(call);
  return declared.filter((one) => used.has(one)).map(inShortForm);
}

function hasValue(node) {
  return ts.isVariableStatement(node) && node.declarationList.declarations.some(({ initializer }) => initializer);
}

function namesOf(declared) {
  const names = ts.isFunctionDeclaration(declared) ? [declared.name] : declared.declarationList.declarations.flatMap(({ name }) => allNodesIn(name)).filter(ts.isIdentifier);
  return names.map((name) => name.getText());
}

/** Values in full, because the reader checks an outcome with them. Of a long function only its head. */
function inShortForm(declared) {
  const text = textOf(declared);
  const isValue = !allNodesIn(declared).some(ts.isBlock);
  if (text.length <= (isValue ? 480 : 160)) return text;

  const ownBlock = declared.body ?? declared.declarationList.declarations[0].initializer?.body;
  return ownBlock ? `${inOneLine(declared.getText().slice(0, ownBlock.getStart() - declared.getStart()))}{ … }` : shortened(text);
}

async function outcomeOf(steps, run) {
  const last = steps.at(-1);
  try {
    const things = thingsIn(last);
    const value = await run();
    const gave = [];
    for (const one of things.length > 1 ? await Promise.all(value) : [value]) gave.push(await shown(one));
    return { things, gave };
  } catch (error) {
    return { things: [last], gave: [asItLooks(error?.message ?? String(error))], isThrown: true, breaks: error instanceof TypeError || error instanceof ReferenceError ? String(error) : undefined };
  }
}

/** What stands in the list that a call ends with, and else the end itself. */
function thingsIn(last) {
  const { expression } = parse(sentencesFile, `(${last})`).statements[0]?.expression ?? {};
  const isList = expression && ts.isArrayLiteralExpression(expression) && expression.elements.length > 1;
  return isList && !expression.elements.some(ts.isSpreadElement) ? expression.elements.map(textOf) : [last];
}

async function shown(value) {
  if (value === undefined) return undefined;
  if (value instanceof Response) return shortened([value.status, ...headersOf(value), await value.text()].join(" ").trim());
  return typeof value === "string" ? asItLooks(value) : asDeepAsFits(value);
}

/** Those that the code has set itself, with capitals as a request writes them: `Retry-After: 60`. */
function headersOf({ headers }) {
  return [...headers].filter(([name]) => name !== "content-type").map(([name, value]) => `${name.replace(/\b[a-z]/g, (letter) => letter.toUpperCase())}: ${value}`);
}

/** What stands last in a long outcome is often what the sentence is about, so its first part gives way. */
function asDeepAsFits(value) {
  const texts = [5, 3, 2, 1].map((depth) => inspect(value, { breakLength: Infinity, compact: true, depth }).replaceAll("[Object]", "{ … }").replaceAll("[Array]", "[ … ]"));
  return texts.find((text) => text.length <= 160) ?? shortened(texts.at(-1));
}

/** Up to five lines stand in one, with a sign for each new line. A longer text stands below its call, the same one only once. */
function asItLooks(text) {
  const lines = text.split("\n");
  if (text === "") return inspect(text);
  if (lines.length === 1) return shortened(text);
  if (lines.length <= 5 && text.length <= 160) return lines.join(" ↵ ");
  if (longTexts.has(text)) return "the same text as above";
  longTexts.add(text);

  const rest = lines.length > 20 ? [`… ${lines.length - 20} more lines`] : [];
  return [...lines.slice(0, 20), ...rest].map((line) => `\n        | ${line}`).join("");
}

// The code

/** The lines where a piece stands, in the functions that the calls name if one of these holds it. `…` in a piece is any text of the line, and a space also a new line. */
function placesOf(piece, tried) {
  const pattern = piece.trim().replace(/[\\^$.*+?()[\]{}|]/g, "\\$&").replace(/\s+/g, "\\s*").replaceAll("…", ".*?");
  const places = sources.flatMap((source) => [...source.text.matchAll(new RegExp(pattern, "g"))].map((match) => placeOf(source, match)));
  const onePerLine = places.filter(({ name }, index) => places[index - 1]?.name !== name);

  const called = functions.filter(({ name }) => tried.some(({ call }) => new RegExp(`\\b${name}\\(|<${name}\\b`).test(call)));
  const innermost = called.filter(({ node }) => !called.some((other) => other.node !== node && holds(node, other.node)));
  const isInside = (place) => ({ node }) => node.getSourceFile() === place.source && lineOf(node) <= place.line && place.line <= lastLineOf(node);
  const reached = [innermost, called].map((functions) => onePerLine.filter((place) => functions.some(isInside(place))));
  return reached.find((places) => places.length > 0) ?? onePerLine;
}

/** Up to three places are all shown. What reads the same stands there once. */
function linesOfCode(code) {
  const shown = code.flatMap(({ piece, places }) => (places.length === 0 ? [{ name: "?", text: piece }] : seenOf(places)));
  return [...Map.groupBy(shown, ({ text }) => text)].map(([text, same]) => `  ${[...new Set(same.map(({ name }) => name))].join(", ")}  ${text}`);
}

function seenOf(places) {
  return places.length > 3 ? places.slice(0, 1) : places;
}

function placeOf(source, match) {
  const [first, last] = [match.index, match.index + match[0].length].map((position) => source.getLineAndCharacterOfPosition(position).line);
  const lines = source.text.split("\n").slice(first, last + 1).map((line) => line.trim());
  return { source, line: first + 1, name: nameOf(source, first + 1), text: lines.join(" ") };
}

function nameOf(source, line) {
  return files.length === 1 ? `:${line}` : `${basename(source.fileName)}:${line}`;
}

/** The lines of the statement that begins at a place. What stands in a block tells something of its own. */
function linesFrom({ source, line }) {
  const begins = allNodesIn(source).filter((node) => ts.isStatement(node) && lineOf(node) === line && !childrenOf(node).some(ts.isBlock));
  return { source, from: line, to: Math.max(line, ...begins.map(lastLineOf)) };
}

// The questions

function questionsAbout({ sentence, code, tried }) {
  const words = sentence.split(" ");
  const start = `"${words.length > 8 ? `${words.slice(0, 8).join(" ")} …` : sentence}":`;

  return [
    ...code.filter(({ places }) => places.length === 0).map(({ piece }) => `${start} ${asCode(piece)} stands nowhere.`),
    ...code.filter(({ places }) => places.length > 3).map(({ piece, places }) => `${start} ${asCode(piece)} stands in ${places.length} places (${firstOf(places)}). Give a longer piece of the line.`),
    ...tried.filter(({ breaks }) => breaks).map(({ call, breaks }) => `${start} ${asCode(inShort(call))} breaks: ${breaks}`),
    ...tried.filter(({ call }) => !showsWhatWasCalled(call)).map(({ call }) => `${start} ${asCode(inShort(call))} does not say what was called. Can the call itself stand there?`),
    ...(tried.length > 0 && tried.every(showsNothing) && !silent.some((name) => sentence.includes(`\`${name}`)) ? [`${start} its calls gave nothing. Can they end with something that shows what happened?`] : []),
    ...openLimits.filter((limit) => limit.sentence === sentence).map(({ text, tries }) => `${start} ${asCode(text)} has two sides, and ${tries === 1 ? "one" : "no"} call tries it.`),
  ];
}

function inShort(call) {
  const text = call.replace(/\n\s+/g, " ");
  return text.length > 80 ? `${text.slice(0, 80)}…` : text;
}

/** A function that gives nothing back. A field that is not there is an outcome. */
function showsNothing({ call, gave }) {
  return gave.every((one) => one === undefined) && call.endsWith(")");
}

/** The limits that fewer than two outcomes try, counted over all sentences that show their line. */
function limitsTriedOnOneSide() {
  const limits = sources.flatMap(allNodesIn).filter(isLimit).flatMap((limit) => {
    const shownBy = rows.filter(({ code }) => code.flatMap(({ places }) => seenOf(places)).some(({ source, line }) => source === limit.getSourceFile() && line === lineOf(limit)));
    const tries = shownBy.flatMap(({ tried }) => tried).reduce((sum, { call }) => sum + outcomesOf(call), 0);
    return shownBy.length > 0 && tries < 2 ? [{ sentence: shownBy[0].sentence, text: limit.getText(), tries }] : [];
  });
  return [...new Map(limits.map((limit) => [limit.text, limit])).values()];
}

/** A call that ends with a list, or with several fields, shows two sides at once. */
function outcomesOf(call) {
  return /^[[{].*,/.test(call.split(/;\s+/).at(-1)) ? 2 : 1;
}

function firstOf(places) {
  return [...places.slice(0, 3).map(({ name }) => name), "…"].join(", ");
}

/** `days > 7`, and what rounds or caps: it is easily wrong by one. */
function isLimit(node) {
  if (ts.isCallExpression(node)) return /^Math\.(min|max|ceil|floor|round|trunc)$/.test(node.expression.getText());
  return ts.isBinaryExpression(node) && ["<", ">", "<=", ">="].includes(node.operatorToken.getText());
}

function showsWhatWasCalled(call) {
  return [...call.matchAll(/(<?)\b(\w+)(\(?)/g)].some(([, opens, name, isCalled]) => (opens || isCalled) && callable.has(name));
}

/** The functions of the code, those of the file with the sentences, and what it imports. */
function namesToCall() {
  const own = sourceOf(sentencesFile);
  const imported = childrenOf(own).filter(ts.isImportDeclaration).flatMap(allNodesIn).filter(ts.isIdentifier).map((name) => name.getText());
  return new Set([...[...functions, ...functionsIn([own])].map(({ name }) => name), ...imported]);
}

function functionsIn(sources) {
  return sources.flatMap(allNodesIn).filter(ts.isFunctionLike).map((node) => ({ node, name: (node.name ?? node.parent.name)?.getText() })).filter(({ name }) => name);
}

/** Those that a sentence names in code signs, though no `return` of theirs has a value. */
function functionsThatGiveNothing() {
  const named = new Set(rows.flatMap(({ sentence }) => [...sentence.matchAll(/`(\w+)(\([^`]*\))?`/g)].map(([, name]) => name)));
  return functions.filter(({ name, node }) => named.has(name) && node.body && ts.isBlock(node.body) && !givesSomething(node.body)).map(({ name }) => name);
}

function givesSomething(node) {
  if (ts.isReturnStatement(node)) return node.expression !== undefined;
  return ts.isThrowStatement(node) || childrenOf(node).some((child) => !ts.isFunctionLike(child) && givesSomething(child));
}

/** For the reader, who has to look at these without help. A question about them made writers change good code. */
function decisionsWithoutSentence() {
  const named = rows.flatMap(({ code }) => code.flatMap(({ places }) => seenOf(places))).map(linesFrom);
  const isNamed = (node) => named.some(({ source, from, to }) => source === node.getSourceFile() && from <= lineOf(node) && lineOf(node) <= to);
  const open = sources.flatMap(allNodesIn).filter((node) => isDecision(node) && isNew(node) && !isNamed(node));
  return [...new Set(open.map((node) => nameOf(node.getSourceFile(), lineOf(node))))];
}

/** In a file that has changes, only its new lines count. */
function isNew(node) {
  const lines = changes?.get(resolve(node.getSourceFile().fileName)) ?? "all";
  return lines === "all" || lines.has(lineOf(node));
}

function isDecision(node) {
  if (ts.isBinaryExpression(node) && ["===", "!==", "&&", "||", "??"].includes(node.operatorToken.getText())) return true;
  return isLimit(node) || ts.isIfStatement(node) || ts.isConditionalExpression(node) || ts.isCaseClause(node) || ts.isCatchClause(node);
}

function asCode(text) {
  return `\`${text}\``;
}
