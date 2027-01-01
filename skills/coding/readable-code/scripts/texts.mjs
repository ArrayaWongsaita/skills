/** How code and values read in the block that the script prints. */
import { inspect } from "node:util";
import { childrenOf } from "./nodes.mjs";
import { ts } from "./typescript.mjs";

/** About as much as the description of a pull request shows without scrolling. */
export const widthOfLines = 120;

/** The text of a node in one line, without `await`. A new line of a text that it holds stays to be seen. */
export function textOf(node) {
  return inOneLine(withoutAwait(node)).replace(/;$/, "");
}

/** Without what a formatter puts at the ends of lines: `book(\n  "Ben",\n)` reads `book("Ben")`. */
export function inOneLine(text) {
  return text.replace(/,?\s*\n\s*(?=[)\]])/g, "").replace(/,?\s*\n\s*(?=\})/g, " ").replace(/(?<=[([])\s*\n\s*/g, "").replace(/\s*\n\s*/g, " ");
}

function withoutAwait(node) {
  if (ts.isTemplateLiteralToken(node)) return node.getText().replaceAll("\n", " ↵ ");

  const inside = ts.isParenthesizedExpression(node) ? node.expression : node;
  if (ts.isAwaitExpression(inside)) return withoutAwait(inside.expression);

  const lastFirst = childrenOf(node).toSorted((one, other) => other.pos - one.pos);
  return lastFirst.reduce((text, child) => {
    const [from, to] = [child.getStart(), child.getEnd()].map((position) => position - node.getStart());
    return text.slice(0, from) + withoutAwait(child) + text.slice(to);
  }, node.getText());
}

export function inLines(steps) {
  return asManyAsFit(steps, "; ", widthOfLines).join(";\n      ");
}

/** As many texts in each line as fit into it. One that has several lines itself stands alone. */
export function asManyAsFit(texts, between, width) {
  const lines = [];
  for (const text of texts) {
    const together = [...lines.slice(-1), text].join(between);
    if (together.length <= width && !together.includes("\n")) lines.splice(-1, 1, together);
    else lines.push(text);
  }
  return lines;
}

/** In one line when it fits, and else a line for each thing: a list that was cut short did not show its order. */
export function inFull(value) {
  const inOneLine = inspect(value, { depth: 8, breakLength: Infinity, compact: true });
  if (inOneLine.length <= widthOfLines - 10) return inOneLine;
  return inspect(value, { depth: 8, breakLength: widthOfLines - 10, compact: true, maxStringLength: 60, maxArrayLength: 12 });
}

export function shortened(text) {
  return text.length > 160 ? `${text.slice(0, 160)} …` : text;
}

export function asShortAsItCanBe(date) {
  return Number.isNaN(date.getTime()) ? "Invalid Date" : date.toISOString().replace("T00:00:00.000Z", "").replace(":00.000Z", "Z");
}
