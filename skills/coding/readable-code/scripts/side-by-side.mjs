#!/usr/bin/env node
// Puts the request and the code side by side: each sentence, the code that does it, and what came out when it was called.
// It runs the calls and looks the code up, so nothing in it is told from memory. Below this block it asks the writer
// about what is open.
//
//   node side-by-side.mjs <file with the sentences> <file with code ...>
//   node side-by-side.mjs --pull-request <file with the sentences> <file with code ...> >> description.md
//
//   export default [
//     ["The sentence of the request.", "a piece of its line", () => cancel(1), () => { day = 13; return cancel(2); }],
//     ["A sentence that two lines do.", ["a piece of the one", "a piece of the other"]],
//     ["A sentence whose code is not written yet.", () => cancel(1)],
//   ];
import { readFileSync } from "node:fs";
import { basename, relative, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { inspect } from "node:util";
import { changedLines } from "./changes.mjs";
import "./import-hooks.mjs";
import { allNodesIn, childrenOf, holds, isInFunction, lastLineOf, lineOf, nameOf as nameOfFunction } from "./nodes.mjs";
import { emptyPage, isOnPage, openPage, seenOnPage } from "./page.mjs";
import { asManyAsFit, asShortAsItCanBe, inFull, inLines, inOneLine, shortened, textOf, widthOfLines } from "./texts.mjs";
import { parse, stop, ts } from "./typescript.mjs";
import { beginCall, isWatched, seenIn, watch, watchedPlaces } from "./watch.mjs";

const isForPullRequest = process.argv.includes("--pull-request");
const [sentencesFile, ...files] = process.argv.slice(2).filter((word) => word !== "--pull-request");
if (files.length === 0) stop("node side-by-side.mjs [--pull-request] <file with the sentences> <file with code ...>");
const sources = files.map(sourceOf);
const functions = functionsIn(sources);
const changes = changedLines();
watch(sources);

const longTexts = new Set();
Date.prototype[inspect.custom] = function () { return asShortAsItCanBe(this); };

const isForAPage = /\.[jt]sx$/.test(sentencesFile);
const hasPage = isForAPage && (await openPage());
const rows = [];
for (const { sentence, pieces, calls } of await rowsIn(sentencesFile)) {
  const tried = [];
  for (const { steps, run } of calls) {
    const one = { steps, call: inLines(steps) };
    beginCall(one);
    tried.push(Object.assign(one, await outcomeOf(steps, run)));
    if (hasPage) await emptyPage();
  }
  rows.push({ sentence, code: pieces.map((piece) => ({ piece, places: placesOf(piece, tried) })), tried });
}
const allTried = rows.flatMap(({ tried }) => tried);
if (allTried.some(({ breaks }) => /^ReferenceError: (document|window) is not defined/.test(breaks))) stop(whatItNeeds());

const sentences = withWhatStandsBelow(rows);
const used = usedByCalls();
const [withoutCall, withoutSentence] = [placesThatNoCallShows(), decisionsWithoutSentence()];
const lastLines = [];
if (withoutCall.length > 0) lastLines.push(`No call shows what these lines do: ${namesOfLines(withoutCall)}`);
if (withoutSentence.length > 0) lastLines.push(`No sentence names what these lines decide: ${namesOfLines(withoutSentence)}`);
console.log(withoutSpacesAtEnds(isForPullRequest ? asList() : asBlock()));

const callable = namesToCall();
const silent = functionsThatGiveNothing();
const withoutLine = rows.filter(({ code }) => code.length === 0);
const questions = rows.flatMap(questionsAbout);
questions.push(...withoutCall.filter(({ sentence }) => sentence === undefined).map(({ node, line, text }) => `No call gets to ${asCode(inShort(text))} (${nameOf(node.getSourceFile(), line)}).`));
if (withoutLine.length > 0) questions.push(`${withoutLine.length === 1 ? "1 sentence has" : `${withoutLine.length} sentences have`} no line yet, such as "${withoutLine[0].sentence}": put a piece of its line behind each.`);
if (silent.length > 0) questions.push(`${silent.map(asCode).join(" and ")} ${silent.length === 1 ? "gives nothing back. Does the request say that it gives something?" : "give nothing back. Does the request say that they give something?"}`);
if (questions.length > 0) (isForPullRequest ? console.error : console.log)(["", "To look at:", ...questions.map((question) => `- ${question}`)].join("\n"));
process.exit(0);

/** For a reply. A sentence whose line says it all stands directly above the next one. */
function asBlock() {
  const top = used.length > 0 ? [["The calls use:", ...used].join("\n").replaceAll("\n", "\n  ")] : [];
  const lines = sentences.flatMap(({ sentence, below, hasCalls }) => [...asManyAsFit(sentence.split(" "), " ", widthOfLines), ...below, ...(hasCalls ? [""] : [])]);
  return ["```text", [...top, lines.join("\n").trimEnd(), ...lastLines].join("\n\n"), "```"].join("\n");
}

/** For the description of a pull request, where GitHub keeps what the reviewer has ticked off. */
function asList() {
  const title = `\nEach sentence of the request, its lines in ${files.map((file) => asCode(relative(process.cwd(), resolve(file)))).join(" and ")}, and what came out when they were called:`;
  const top = used.length > 0 ? [`<details><summary>The calls use these values.</summary>\n\n\`\`\`ts\n${used.join("\n")}\n\`\`\`\n\n</details>`] : [];
  const list = sentences.flatMap(({ sentence, below }) => [`- [ ] ${sentence}`, ...(below.length > 0 ? ["  ```text", ...below, "  ```"] : [])]);
  return [title, ...top, list.join("\n"), ...lastLines].join("\n\n");
}

function withoutSpacesAtEnds(text) {
  return text.replace(/ +$/gm, "");
}

function sourceOf(file) {
  return parse(file, readFileSync(file, "utf8"));
}

async function rowsIn(file) {
  const rows = await import(pathToFileURL(resolve(file)).href).then((module) => module.default).catch((error) => {
    stop(`${file} cannot run: ${error.message}\n${whatItNeeds()}`);
  });
  if (!Array.isArray(rows) || !rows.every(Array.isArray)) stop(`${file} has no rows, one for each sentence: export default [["The sentence.", "a piece of its line", () => cancel(1)]];`);

  const inFile = childrenOf(sourceOf(file)).find(ts.isExportAssignment)?.expression.elements ?? [];
  return rows.map(([sentence, ...rest], index) => {
    const pieces = rest.flat().filter((one) => typeof one === "string");
    const calls = rest.filter((one) => typeof one === "function");
    const written = writtenIn(inFile.length === rows.length ? inFile[index] : undefined, calls);
    return { sentence, pieces, calls: calls.map((run, position) => ({ run, steps: stepsOf(written[position]) })) };
  });
}

function whatItNeeds() {
  const byHand = "When the code needs more than Node and a page, write the block by hand, with what you tried in the way the project runs it.";
  if (!isForAPage) return `A component gets a page when this file is called sentences.tsx. ${byHand}`;
  return hasPage ? byHand : `A component needs jsdom or happy-dom among the packages of the project, which make its page. ${byHand}`;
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

function linesOfCalls(tried) {
  const groups = withTheSameOutcome(tried);
  const texts = groups.flatMap((group, index) => textsOfCall(group, groups[index - 1]?.steps));
  return asManyAsFit(texts, " · ", widthOfLines - 10).map((line) => `      ${line}`);
}

/** `cancel(0), cancel(99) → throws booking-is-unknown`: calls of one step that follow each other and gave the same. */
function withTheSameOutcome(tried) {
  const groups = [];
  for (const one of tried) {
    const last = groups.at(-1);
    if (last && gaveTheSame(last[0], one)) last.push(one);
    else groups.push([one]);
  }
  return groups.map((group) => {
    const ends = asManyAsFit(group.map(({ things }) => things[0]), ", ", widthOfLines - 8).join(",\n      ");
    return group.length === 1 ? group[0] : { ...group[0], things: [ends] };
  });
}

function gaveTheSame(one, other) {
  const haveOneStep = [one, other].every(({ steps, things }) => steps.length === 1 && things.length === 1);
  return haveOneStep && one.gave[0] === other.gave[0] && one.isThrown === other.isThrown;
}

/** A call that ends with a list of things, `[order, mails.length]`, shows each of them with its own value. */
function textsOfCall({ steps, things, gave, isThrown }, before) {
  const texts = [inLines(withoutSameStart([...steps.slice(0, -1), things[0]], before)), ...things.slice(1)];
  const outcomes = gave.map((text) => (text === undefined ? "nothing" : asItLooks(text)));
  return texts.map((text, index) => withOutcome(text, `${isThrown ? "throws " : ""}${outcomes[index]}`));
}

/** What does not fit beside its call goes below it, so that nobody has to scroll to what came out. */
function withOutcome(call, outcome) {
  const lastLine = call.split("\n").at(-1).trim();
  const fits = outcome.startsWith("\n") || `      ${lastLine} → ${outcome}`.length <= widthOfLines;
  return `${call}${fits ? " " : "\n        "}→ ${outcome}`;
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

  for (const { call } of allTried) lookUp(call);
  return declared.filter((one) => used.has(one)).map(inShortForm);
}

function hasValue(node) {
  return ts.isVariableStatement(node) && node.declarationList.declarations.some(({ initializer }) => initializer);
}

function namesOf(declared) {
  const names = ts.isFunctionDeclaration(declared) ? [declared.name] : declared.declarationList.declarations.flatMap(({ name }) => allNodesIn(name)).filter(ts.isIdentifier);
  return names.map((name) => name.getText());
}

/** Values in full, because the reader checks an outcome with them. Of a long function only its head. What is wider than the page keeps its own lines. */
function inShortForm(declared) {
  const [text, lines] = [textOf(declared), declared.getText().replace(/;$/, "").split("\n")];
  const isValue = !allNodesIn(declared).some(ts.isBlock);
  const isList = lines.length > 4 && lines.length <= 14;
  if (text.length <= widthOfLines) return text;
  if (isValue ? text.length <= 480 || isList : text.length <= 160) return lines.join("\n");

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
    const notOnThePage = error?.name === "TestingLibraryElementError" ? error.message.split("\n")[0].replace(/ This could be because .*/, "") : undefined;
    const isBroken = error instanceof TypeError || error instanceof ReferenceError;
    return { things: [last], gave: [notOnThePage ?? error?.message ?? String(error)], isThrown: true, breaks: isBroken ? String(error) : notOnThePage };
  }
}

/** What stands in the list that a call ends with, and else the end itself. */
function thingsIn(last) {
  const { expression } = parse(sentencesFile, `(${last})`).statements[0]?.expression ?? {};
  const isList = expression && ts.isArrayLiteralExpression(expression) && expression.elements.length > 1;
  return isList && !expression.elements.some(ts.isSpreadElement) ? expression.elements.map(textOf) : [last];
}

/** How it looks right after the call, because the next one can change it. A text gets its form where it is printed. */
async function shown(value) {
  if (value instanceof Response) return shownResponse(value);
  if (isOnPage(value)) return seenOnPage(value);
  return value === undefined || typeof value === "string" ? value : inFull(value);
}

async function shownResponse(response) {
  const [head, body] = [[response.status, ...headersOf(response)].join(" "), await response.text()];
  const isShort = head.length + body.length < widthOfLines - 10;
  const things = isShort ? body : thingsOfJson(body);
  return [head, things].join(things.includes("\n") ? "\n" : " ").trim();
}

function thingsOfJson(body) {
  try {
    return inFull(JSON.parse(body));
  } catch {
    return body;
  }
}

/** Those that the code has set itself, with capitals as a request writes them: `Retry-After: 60`. */
function headersOf({ headers }) {
  return [...headers].filter(([name]) => name !== "content-type").map(([name, value]) => `${name.replace(/\b[a-z]/g, (letter) => letter.toUpperCase())}: ${value}`);
}

/** Up to five lines stand in one, with a sign for each new line. A longer text stands below its call, the same one only once. */
function asItLooks(text) {
  const lines = text.split("\n");
  if (text === "") return inspect(text);
  if (lines.length === 1) return shortened(text);
  if (lines.length <= 5 && text.length <= widthOfLines - 10) return lines.join(" ↵ ");
  if (longTexts.has(text)) return "the same as above";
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

/** Sentences that the same lines do stand above these together. */
function withWhatStandsBelow(rows) {
  const lines = rows.map(({ code }) => linesOfCode(code));
  return rows.map(({ sentence, tried }, index) => {
    const isSaidBelow = tried.length === 0 && String(lines[index]) === String(lines[index + 1]);
    return { sentence, below: [...(isSaidBelow ? [] : lines[index]), ...linesOfCalls(tried)], hasCalls: tried.length > 0 };
  });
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
  const [from, to] = [match.index, match.index + match[0].length];
  const [line, lastLine] = [from, to].map((position) => source.getLineAndCharacterOfPosition(position).line + 1);
  const text = source.text.split("\n").slice(line - 1, lastLine).map((line) => line.trim()).join(" ");
  const place = { line, lastLine, text, ...withItsTag(source, { from, to, line, text }) };
  return { source, ...place, name: nameOf(source, place.line) };
}

/** A formatter gives an attribute, or a text between two tags, a line of its own. It reads with its tag: `<button … disabled={isSending} …>`. */
function withItsTag(source, { from, to, line, text }) {
  const part = allNodesIn(source).findLast((node) => {
    if (ts.isJsxAttribute(node)) return node.getStart() <= from && to <= node.end;
    return ts.isJsxElement(node) && node.openingElement.end <= from && to <= node.closingElement.getStart();
  });
  const tag = part?.openingElement ?? part?.parent.parent;
  if (!tag || lineOf(tag) === line || (ts.isJsxElement(part) && /^[{<]/.test(text))) return undefined;

  const ways = ts.isJsxElement(part) ? elementInOneLine(part) : [attributeInItsTag(part, tag)];
  const shown = ways.find((way) => way.length <= widthOfLines - 10);
  return shown && { line: lineOf(part), lastLine: lastLineOf(part), text: shown };
}

/** In full, and without its attributes. */
function elementInOneLine({ openingElement, closingElement }) {
  const name = openingElement.tagName.getText();
  const inside = inOneLine(openingElement.getSourceFile().text.slice(openingElement.end, closingElement.getStart()).trim());
  const short = openingElement.attributes.properties.length > 0 ? `<${name} …>` : `<${name}>`;
  return [tagInOneLine(openingElement), short].map((opening) => opening + inside + closingElement.getText());
}

function attributeInItsTag(attribute, tag) {
  const { properties } = tag.attributes;
  const [before, after] = [attribute === properties[0] ? "" : " …", attribute === properties.at(-1) ? "" : " …"];
  return `<${tag.tagName.getText()}${before} ${tagInOneLine(attribute)}${after}${ts.isJsxSelfClosingElement(tag) ? " />" : ">"}`;
}

/** Without the spaces that a broken-up `disabled={ isSending } >` has left. */
function tagInOneLine(node) {
  return inOneLine(node.getText()).replace(/=\{ ([^{}]*) \}/g, "={$1}").replace(/ >$/, ">");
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
  const isSilent = silent.some((name) => sentence.includes(`\`${name}`));

  return [
    ...code.filter(({ places }) => places.length === 0).map(({ piece }) => `${start} ${asCode(piece)} stands nowhere.`),
    ...code.filter(({ places }) => places.length > 3).map(({ piece, places }) => `${start} ${asCode(piece)} stands in ${places.length} places (${firstOf(places)}). Give a longer piece of the line.`),
    ...tried.filter(({ breaks }) => breaks).map(({ call, breaks }) => `${start} ${asCode(inShort(call))} breaks: ${breaks}`),
    ...tried.filter(({ call }) => !showsWhatWasCalled(call)).map(({ call }) => `${start} ${asCode(inShort(call))} does not say what was called. Can the call itself stand there?`),
    ...tried.filter(({ steps }) => onlyCompares(steps.at(-1))).map(({ call, gave }) => `${start} ${asCode(inShort(call))} gives only ${asCode(gave[0])}. End it with what came out.`),
    ...(tried.length > 0 && tried.every(showsNothing) && !isSilent ? [`${start} its calls gave nothing. Can they end with something that shows what happened?`] : []),
    ...withoutCall.filter((place) => place.sentence === sentence).map((place) => `${start} ${whatIsMissing(place)}`),
  ];
}

function inShort(call) {
  const text = call.replace(/\n\s+/g, " ");
  return text.length > 80 ? `${text.slice(0, 80)}…` : text;
}

/** `names(orders) === "Ann, Cy"` keeps from the reader what came out. */
function onlyCompares(last) {
  const { expression } = parse(sentencesFile, `(${last})`).statements[0]?.expression ?? {};
  return expression && ts.isBinaryExpression(expression) && ["===", "!==", "==", "!="].includes(expression.operatorToken.getText());
}

/** A function that gives nothing back. A field that is not there is an outcome. */
function showsNothing({ call, gave }) {
  return gave.every((one) => one === undefined) && call.endsWith(")");
}

/** What no call gets to, and places in the lines of the sentences where the calls have not shown all that has to be seen. Each thing is asked about once. */
function placesThatNoCallShows() {
  const open = placesThatNoCallProves();
  const unreached = placesThatNoCallReaches().filter((place) => !open.some(({ node }) => node !== place.node && holds(node, place.node)));
  const reached = open.filter(({ node }) => !unreached.some(({ runs }) => holds(runs, node)));
  const innermost = reached.filter(({ node }) => !reached.some((other) => other.node !== node && holds(node, other.node)));
  const proved = innermost.filter(({ text }, index) => innermost.findIndex((other) => other.text === text) === index);
  return [...unreached, ...proved].toSorted((one, other) => one.place - other.place);
}

/** A limit that no call stands at, an order, a filter or a rounding that changes nothing. */
function placesThatNoCallProves() {
  return watchedPlaces.flatMap((place, index) => {
    const named = rows.filter((row) => names(row, place));
    if (named.length === 0 || (allTried.length > 0 && !isWatched(place.node.getSourceFile()))) return [];

    const own = named.flatMap(({ tried }) => tried);
    const isOwn = place.needs.includes("matters") && own.length > 0;
    const seen = seenIn(place, isOwn ? own : allTried);
    const missing = place.needs.find((need) => !seen.has(need));
    return missing ? [{ ...place, place: index, sentence: named[0].sentence, missing, isOwn }] : [];
  });
}

/** What stands outside of the functions runs when the program starts, so no call can get there. */
function placesThatNoCallReaches() {
  if (allTried.length === 0) return [];
  const places = watchedPlaces.filter((place) => place.runs && isInFunction(place.node) && isNew(place.node) && isWatched(place.node.getSourceFile()) && seenIn(place, allTried).size === 0);
  const first = places.filter((place, index) => !places.slice(0, index).some(({ runs }) => holds(runs, place.node)));
  const own = first.filter((place) => !first.some((other) => other !== place && calls(other.runs, place.text)));
  return own.map((place) => ({ ...place, place: watchedPlaces.indexOf(place), sentence: rows.find((row) => names(row, place))?.sentence, missing: "ran" }));
}

/** `refuse` in `refuse("no-room")` or `list.map(refuse)`, but not in `desk.refuse`. */
function calls(node, name) {
  return allNodesIn(node).some((one) => ts.isIdentifier(one) && one.getText() === name && !(ts.isPropertyAccessExpression(one.parent) && one.parent.name === one));
}

/** Does a sentence name this line, or one that runs after it? */
function names({ code }, { node, line, runs = node }) {
  const last = runs === node ? line : lastLineOf(runs);
  return code.flatMap(({ places }) => seenOf(places)).some((place) => place.source === node.getSourceFile() && place.line <= last && line <= place.lastLine);
}

/** A sentence has to be shown by its own calls, if it has any. One call at a limit is enough for all sentences. */
function whatIsMissing({ text, missing, isOwn }) {
  if (missing === "ran") return `no call gets to ${asCode(inShort(text))}.`;
  if (missing === "at its limit") return `no call stands exactly at the limit of ${asCode(text)}.`;
  if (missing !== "matters") return `every call stands on the same side of ${asCode(text)}.`;
  return isOwn ? `its calls would look the same without ${asCode(text)}. Give them something where it matters.` : `no call shows what ${asCode(text)} does.`;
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
  return sources.flatMap(allNodesIn).filter(ts.isFunctionLike).map((node) => ({ node, name: nameOfFunction(node) })).filter(({ name }) => name);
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
  return sources.flatMap(allNodesIn).filter((node) => isDecision(node) && isNew(node) && !isNamed(node)).map((node) => ({ node, line: lineOf(node) }));
}

/** `office.ts:4, :6, prices.ts:2` */
function namesOfLines(places) {
  const perFile = [...Map.groupBy(places, ({ node }) => node.getSourceFile())].map(([source, inFile]) => {
    const [first, ...others] = new Set(inFile.map(({ line }) => line));
    return [nameOf(source, first), ...others.map((line) => `:${line}`)];
  });
  return perFile.flat().join(", ");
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
