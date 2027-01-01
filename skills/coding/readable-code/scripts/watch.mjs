// What the calls show of the code: which lines ran, whether a limit was tried at its very number, and whether an order, a
// filter or a rounding has changed anything. The code runs with a watcher at each of these places while the calls are made.
import { realpathSync } from "node:fs";
import { allNodesIn, blockOf, lineOf, nameOf, statementOf } from "./nodes.mjs";
import { ts } from "./typescript.mjs";

const LIMITS = { "<": (a, b) => a < b, ">": (a, b) => a > b, "<=": (a, b) => a <= b, ">=": (a, b) => a >= b };
const [ORDERS, ROUNDINGS, CAPS] = [["toSorted", "sort", "toReversed", "reverse"], ["floor", "ceil", "round", "trunc"], ["min", "max"]];

/** Each place with what has to be seen there (`needs`), what runs when it is reached (`runs`), and what was seen there in which call. */
export const watchedPlaces = [];
const [texts, loaded] = [new Map(), new Set()];
let call = "before the calls";
let [ran, leftOut] = [];

/** Node gets the code of these files with the watchers in it. */
export function watch(sources) {
  for (const source of sources) texts.set(realpathSync(source.fileName), withWatchers(source));
}

export function watchedText(file) {
  if (texts.has(file)) loaded.add(file);
  return texts.get(file);
}

/** Code that runs in a program of its own is not loaded here. */
export function isWatched(source) {
  return loaded.has(realpathSync(source.fileName));
}

export function beginCall(next) {
  call = next;
}

/** What was seen in some calls, and before the first one. */
export function seenIn({ seen }, calls) {
  return new Set(["before the calls", ...calls].flatMap((one) => [...(seen.get(one) ?? [])]));
}

// The watchers. Each gives back what the code would have got without it.

globalThis.__watcher = {
  /** Seen before the value is there, because a line that throws was reached too. */
  reached(place) {
    see(place, "ran");
  },
  step(_, value) {
    return value;
  },
  limit(place, left, sign, right) {
    const isTrue = LIMITS[sign](left, right);
    if (typeof left === "string") watchedPlaces[place].needs = [];
    if (Number(left) === Number(right)) see(place, "at its limit");
    see(place, `is ${isTrue}`);
    return isTrue;
  },
  cap(place, name, ...values) {
    const taken = Math[name](...values);
    see(place, `takes ${values.indexOf(taken)}`);
    return taken;
  },
  rounded(place, value) {
    if (!Number.isInteger(value)) see(place, "matters");
    return value;
  },
  /** An order runs again without each of its rules: does the list look the same? */
  list(place, list, name, ...how) {
    if (!Array.isArray(list)) see(place, "matters");
    if (!Array.isArray(list) || leftOut !== undefined) return list[name](...how);

    const [before, outside, rules] = [[...list], ran, new Set()];
    ran = rules;
    const after = list[name](...how);
    ran = outside;

    if (isOther(before, after)) see(place, "matters");
    for (const rule of rules) if (isOtherWithout(rule, before, how, after)) see(rule, "matters");
    return after;
  },
  /** One that runs outside of an order is no rule of it, such as `total - paid || fee`. */
  rule(place, value) {
    if (ran) ran.add(place);
    else see(place, "matters");
    return leftOut === place ? 0 : value;
  },
};

/** An order that runs again without a rule is no call. */
function see(place, ...facts) {
  if (leftOut !== undefined) return;
  const { seen } = watchedPlaces[place];
  seen.set(call, new Set([...(seen.get(call) ?? []), ...facts]));
}

function isOther(one, other) {
  return one.length !== other.length || one.some((thing, index) => thing !== other[index]);
}

function isOtherWithout(rule, before, how, after) {
  leftOut = rule;
  try {
    return isOther(before.toSorted(...how), after);
  } catch {
    return true;
  } finally {
    leftOut = undefined;
  }
}

// Where they stand in the code

function withWatchers(source) {
  const edits = allNodesIn(source).flatMap(watchersAt).map((edit, order) => ({ ...edit, order }));
  edits.sort((one, other) => one.from - other.from || Number(other.isEnd) - Number(one.isEnd) || one.order - other.order);

  let [text, done] = ["", 0];
  for (const { from, to, by } of edits) {
    text += source.text.slice(done, from) + by;
    done = to;
  }
  return text + source.text.slice(done);
}

function watchersAt(node) {
  return [...watchersOfWhatRuns(node), ...watchersOfWhatMatters(node)];
}

function watchersOfWhatRuns(node) {
  const { parent } = node;
  if (ts.isBlock(node) && ts.isFunctionLike(parent)) {
    const start = node.getStart() + 1;
    return [{ from: start, to: start, by: `__watcher.reached(${placeOf(node, [], { line: lineOf(parent), text: nameOf(parent) ?? parent.getText(), runs: node })});` }];
  }
  if (isStep(node)) {
    const statement = statementOf(node);
    const text = statement === node ? nameOf(parent) ?? node.getText() : headOf(statement);
    return [putBefore(node, `step(__watcher.reached(${placeOf(node, [], { text, runs: blockOf(statement) })})`), putAfter(node)];
  }
  return isCallThatNeedsALeftSide(node) ? [putBefore(node, `step(__watcher.reached(${placeOf(node, [], { runs: node })})`), putAfter(node)] : [];
}

/** The value of a statement or of a short function. A function keeps the name that it gets from its `const`. */
function isStep(node) {
  const { parent } = node;
  if (!parent || ts.isFunctionLike(node) || ts.isClassExpression(node) || ts.isStringLiteral(node) && ts.isExpressionStatement(parent)) return false;
  if (ts.isBinaryExpression(node) && node.operatorToken.getText() === ",") return false;
  if (ts.isArrowFunction(parent)) return parent.body === node && !ts.isBlock(node);
  if (ts.isVariableDeclaration(parent)) return parent.initializer === node;
  return (ts.isReturnStatement(parent) || ts.isThrowStatement(parent) || ts.isExpressionStatement(parent) || ts.isForOfStatement(parent)) && parent.expression === node;
}

/** `refuse("is-unknown")` in `found ?? refuse("is-unknown")`, and a call in one of the two cases of a `? :`. */
function isCallThatNeedsALeftSide(node) {
  const { parent } = node;
  if (!ts.isCallExpression(node) || isRuleOfAnOrder(node)) return false;
  if (ts.isConditionalExpression(parent)) return parent.condition !== node;
  return ts.isBinaryExpression(parent) && parent.right === node && ["??", "||", "&&"].includes(parent.operatorToken.getText());
}

/** `daysToStart > 7` becomes `__watcher.limit(3, daysToStart, ">", 7)`. Its two sides can have watchers of their own. */
function watchersOfWhatMatters(node) {
  const [start, sign] = [node.getStart(), ts.isBinaryExpression(node) ? node.operatorToken.getText() : undefined];
  if (sign in LIMITS) {
    return [putBefore(node, `limit(${placeOf(node, ["at its limit", "is true", "is false"])}`), { from: node.left.end, to: node.right.getStart(), by: `, "${sign}", ` }, putAfter(node)];
  }
  if (isRuleOfAnOrder(node)) return [putBefore(node, `rule(${placeOf(node, ["matters"])}`), putAfter(node)];
  if (!ts.isCallExpression(node) || !ts.isPropertyAccessExpression(node.expression) || hasQuestionMark(node.expression)) return [];

  const { name, expression } = node.expression;
  const [called, isMath, values] = [name.getText(), expression.getText() === "Math", node.arguments];
  if (isMath && ROUNDINGS.includes(called) && values.length === 1) {
    return [putBefore(values[0], `rounded(${placeOf(node, ["matters"])}`), putAfter(values[0])];
  }
  if (isMath && CAPS.includes(called) && values.length > 1 && !values.some(ts.isSpreadElement)) {
    return [{ from: start, to: values[0].getStart(), by: `__watcher.cap(${placeOf(node, values.map((_, index) => `takes ${index}`))}, "${called}", ` }];
  }
  if ([...ORDERS, "filter"].includes(called) && expression.kind !== ts.SyntaxKind.SuperKeyword) {
    const place = placeOf(node, ["matters"], { line: lineOf(name), text: node.getText().slice(expression.end - start).trim() });
    return [putBefore(node, `list(${place}`), { from: expression.end, to: values[0]?.getStart() ?? node.end - 1, by: `, "${called}"${values.length > 0 ? ", " : ""}` }];
  }
  return [];
}

function putBefore(node, begin) {
  return { from: node.getStart(), to: node.getStart(), by: `__watcher.${begin}, ` };
}

function putAfter(node) {
  return { from: node.end, to: node.end, by: ")", isEnd: true };
}

function placeOf(node, needs, { line = lineOf(node), text = node.getText(), runs } = {}) {
  return watchedPlaces.push({ node, line, text, needs, runs, seen: new Map() }) - 1;
}

/** `for (const order of orders)` without what it does. */
function headOf(statement) {
  return ts.isForOfStatement(statement) ? statement.getText().slice(0, statement.statement.getStart() - statement.getStart()).trim() : statement.getText();
}

/** `b.points - a.points`, `a.name.localeCompare(b.name)` or `byName(a, b)`, beside `||`. */
function isRuleOfAnOrder(node) {
  const { parent } = node;
  if (!parent || !ts.isBinaryExpression(parent) || parent.operatorToken.getText() !== "||") return false;
  return ts.isBinaryExpression(node) ? node.operatorToken.getText() === "-" : ts.isCallExpression(node) && /(^|\.)(localeCompare|(by|compare)[A-Z]\w*)$/.test(node.expression.getText());
}

/** `list?.filter(…)` and `of?.list.filter(…)`: what stands before `.filter` may be nothing. */
function hasQuestionMark(node) {
  return node.questionDotToken !== undefined || (node.expression !== undefined && !ts.isParenthesizedExpression(node) && hasQuestionMark(node.expression));
}
