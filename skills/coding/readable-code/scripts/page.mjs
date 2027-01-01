// A page for code that needs one, such as a React component, and what a person reads on it.
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { inspect } from "node:util";
import { widthOfLines } from "./texts.mjs";
import { fileOf } from "./typescript.mjs";

const [ADDRESS, EMPTY_PAGE] = ["http://localhost/", "<!doctype html><body></body>"];
/** Node has these as well, but a page takes only its own. */
const OF_THE_PAGE = ["Event", "EventTarget", "CustomEvent", "navigator", "location", "history", "localStorage", "sessionStorage"];
const afterEachCall = [];

/** Gives the code all that a browser has and Node has not, or `false` when the project has nothing to make a page with. */
export async function openPage() {
  const window = await windowOfTheProject();
  if (!window) return false;

  for (const name of namesIn(window).filter((name) => !(name in globalThis) || OF_THE_PAGE.includes(name))) {
    const isMethod = /^[a-z]/.test(name) && typeof window[name] === "function";
    Object.defineProperty(globalThis, name, { value: isMethod ? window[name].bind(window) : window[name], configurable: true, writable: true });
  }
  Object.assign(globalThis, { afterEach: (run) => afterEachCall.push(run), IS_REACT_ACT_ENVIRONMENT: true });
  process.env.NODE_ENV = "test";
  window.Node.prototype[inspect.custom] = function () { return seenOnPage(this); };
  return true;
}

/** Testing Library takes away what it has drawn, as it does after a test. */
export async function emptyPage() {
  for (const run of afterEachCall) await run();
  document.body.replaceChildren();
}

async function windowOfTheProject() {
  const { JSDOM } = await ofTheProject("jsdom");
  if (JSDOM) return new JSDOM(EMPTY_PAGE, { url: ADDRESS, pretendToBeVisual: true }).window;
  const { Window } = await ofTheProject("happy-dom");
  return Window && new Window({ url: ADDRESS });
}

async function ofTheProject(name) {
  const file = fileOf(name, resolve("package.json"));
  return file ? import(pathToFileURL(file).href) : {};
}

function namesIn(thing) {
  return thing === null ? [] : [...Object.getOwnPropertyNames(thing), ...namesIn(Object.getPrototypeOf(thing))];
}

// What a person reads there. A tab stands for a step to the right until all lines are there, and this sign for the
// place between two parts that stand beside each other, until it is known what they are.
const BESIDE = "\uE000";
const BLOCKS = new Set("address article aside blockquote body br dd details dialog div dl dt fieldset figure footer form h1 h2 h3 h4 h5 h6 header hr legend li main nav ol p pre section summary table tr ul".split(" "));
const SAID_ALOUD = ["alert", "status", "dialog", "alertdialog"];
const TICKS = { checkbox: "[]", switch: "[]", radio: "()" };
const WITHOUT_TEXT = ["script", "style", "template", "noscript"];

/** A part of a page, a list of them, or what Testing Library gives back when it has drawn something. */
export function isOnPage(value) {
  const parts = partsOf(value);
  return parts.length > 0 && parts.every(isPart);
}

function partsOf(value) {
  if (isPart(value)) return [value.body ?? value];
  if (typeof value?.getByRole === "function") return [value.container ?? document.body];
  return Array.isArray(value) || typeof value?.item === "function" ? [...value] : [];
}

function isPart(value) {
  return typeof value?.nodeType === "number";
}

/** A line for each block: `[Save]` is a button, `Name "Ann"` a field with its text, `[x] News` a box that is ticked. */
export function seenOnPage(value) {
  return linesIn(partsOf(value).map(textOf).join("\n")).join("\n").replaceAll("\t", "  ") || undefined;
}

function linesIn(text) {
  return text.split("\n").map((line) => withSpaces(line).replace(/^(\t*) /, "$1").trimEnd()).filter(Boolean);
}

/** `<i>50</i><i>baht</i>` reads `50 baht`, and `<b>Ann</b>, hello` no `Ann ,`, which would look like a fault of the page. */
function withSpaces(line) {
  const isSpaceThere = new RegExp(`[ ${BESIDE}]* [ ${BESIDE}]*`, "g");
  const goesOn = new RegExp(`${BESIDE}+(?=[,.;:!?)%/’”]|'\\w|["'](?:[\\s,.;:!?)]|$)|$)`, "g");
  const begins = new RegExp(`(?<=^|[\\t(/“‘]|(?:^|\\s)["'])${BESIDE}+`, "g");
  return line.replace(isSpaceThere, " ").replace(goesOn, "").replace(begins, "").replace(new RegExp(`${BESIDE}+`, "g"), " ");
}

function textOf(node) {
  if (node.nodeType === node.TEXT_NODE) return node.textContent.replace(/\s+/g, " ");
  if (isHidden(node)) return "";
  const text = textOfControl(node) ?? textInside(node);
  return isBlock(node) || text.includes("\n") ? `\n${withItsMark(node, text)}\n` : BESIDE + text + BESIDE;
}

function textInside(node) {
  return [...node.childNodes].map(textOf).join("");
}

function isHidden(node) {
  if (node.nodeType !== node.ELEMENT_NODE) return node.nodeType === node.COMMENT_NODE;
  if (WITHOUT_TEXT.includes(node.localName) || node.type === "hidden" || node.hidden || node.getAttribute("aria-hidden") === "true") return true;
  const isFoldedAway = node.parentElement?.matches("details:not([open])") && node.localName !== "summary";
  return isFoldedAway || getComputedStyle(node).display === "none";
}

/** A field has a line of its own, but in a list or a table it stands beside its thing. */
function isBlock(node) {
  return BLOCKS.has(node.localName) || SAID_ALOUD.includes(node.getAttribute?.("role")) || (isField(node) && !node.closest("li, tr, p"));
}

function isField(node) {
  return ["input", "select", "textarea"].includes(node.localName) || node.getAttribute?.("role") in TICKS;
}

function withItsMark(node, text) {
  const [tag, role] = [node.localName, node.getAttribute("role")];
  if (SAID_ALOUD.includes(role)) return `${role}: ${text.trim()}`;
  if (/^h[1-6]$/.test(tag)) return `${"#".repeat(Number(tag[1]))} ${text.trim()}`;
  if (tag === "tr") return [...node.children].map(inWords).join(" | ");
  return tag === "li" ? `${markOf(node)} ${asOneThing(node, text)}` : text;
}

function markOf(item) {
  const list = item.parentElement;
  return list?.localName === "ol" ? `${[...list.children].indexOf(item) + 1}.` : "-";
}

/** `Yoga · 50 baht · [Book]`, so that the order of a list can be seen. */
function asOneThing(node, text) {
  const lines = linesIn(text).map((line, index) => (index === 0 ? line.trim() : line));
  const inOneLine = lines.map((line) => line.replace(/^#+ /, "")).join(" · ");
  return inOneLine.length > widthOfLines - 20 || node.querySelector?.("li") ? lines.join("\n\t") : inOneLine;
}

/** What a person can use, with its name and its state. A label is read with its field. */
function textOfControl(node) {
  const [tag, name, kind] = [node.localName, nameOf(node), node.getAttribute?.("role") ?? node.type];
  if (tag === "label" && node.control) return node.contains(node.control) ? textOf(node.control) : "";
  if (tag === "img" || tag === "svg") return name ? `(picture: ${name})` : "";
  if (tag === "a" && node.href) return `[${name}](${node.getAttribute("href")})`;
  if (kind in TICKS) return `${[...TICKS[kind]].join(isTicked(node) ? "x" : " ")} ${name}${stateOf(node)}`;
  if (tag === "button" || ["button", "submit", "reset"].includes(kind)) return `[${name || node.value}]${stateOf(node)}`;
  if (tag === "select") return `${name} "${node.selectedOptions[0]?.text ?? ""}" of ${[...node.options].map(({ text }) => text).join(", ")}${stateOf(node)}`;
  if (tag === "input" || tag === "textarea") return `${name} "${node.value}"${node.value || !node.placeholder ? "" : ` placeholder "${node.placeholder}"`}${stateOf(node)}`;
}

function nameOf(node) {
  const [said, by] = ["aria-label", "aria-labelledby"].map((name) => node.getAttribute?.(name));
  if (said) return said;
  if (by) return by.split(" ").map((id) => inWords(document.getElementById(id))).join(" ");
  if (node.localName === "img") return node.alt;
  return isField(node) ? inWords(labelOf(node)) : asOneThing(node, textInside(node));
}

function labelOf(field) {
  const label = field.labels?.[0]?.cloneNode(true);
  for (const inside of label?.querySelectorAll("input, select, textarea, button") ?? []) inside.remove();
  return label;
}

function inWords(node) {
  return node ? linesIn(textInside(node)).join(" ").trim() : "";
}

function isTicked(node) {
  return node.checked ?? node.getAttribute("aria-checked") === "true";
}

function stateOf(node) {
  const is = (state) => node.getAttribute(`aria-${state}`) === "true";
  const states = {
    required: node.required || is("required"), disabled: node.disabled || is("disabled"), invalid: is("invalid"),
    pressed: is("pressed"), selected: is("selected"), open: is("expanded"),
  };
  const own = Object.keys(states).filter((state) => states[state]);
  return own.length > 0 ? ` (${own.join(", ")})` : "";
}
