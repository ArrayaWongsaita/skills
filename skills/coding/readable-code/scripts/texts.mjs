/** How code and values read in the block that the script prints. */
import { childrenOf } from "./nodes.mjs";
import { ts } from "./typescript.mjs";

/** The text of a node in one line, without `await`. */
export function textOf(node) {
  return inOneLine(withoutAwait(node)).replace(/;$/, "");
}

/** Without what a formatter puts at the ends of lines: `book(\n  "Ben",\n)` reads `book("Ben")`. */
export function inOneLine(text) {
  return text.replace(/,?\s*\n\s*(?=[)\]])/g, "").replace(/,?\s*\n\s*(?=\})/g, " ").replace(/(?<=[([])\s*\n\s*/g, "").replace(/\s*\n\s*/g, " ");
}

function withoutAwait(node) {
  const inside = ts.isParenthesizedExpression(node) ? node.expression : node;
  if (ts.isAwaitExpression(inside)) return withoutAwait(inside.expression);

  const lastFirst = childrenOf(node).toSorted((one, other) => other.pos - one.pos);
  return lastFirst.reduce((text, child) => {
    const [from, to] = [child.getStart(), child.getEnd()].map((position) => position - node.getStart());
    return text.slice(0, from) + withoutAwait(child) + text.slice(to);
  }, node.getText());
}

/** As many steps in each line as fit into it. */
export function inLines(steps) {
  const lines = [];
  for (const step of steps) {
    const together = [...lines.slice(-1), step].join("; ");
    if (together.length <= 120) lines.splice(-1, 1, together);
    else lines.push(step);
  }
  return lines.join(";\n      ");
}

export function shortened(text) {
  return text.length > 160 ? `${text.slice(0, 160)} …` : text;
}

export function asShortAsItCanBe(date) {
  return Number.isNaN(date.getTime()) ? "Invalid Date" : date.toISOString().replace("T00:00:00.000Z", "").replace(":00.000Z", "Z");
}
