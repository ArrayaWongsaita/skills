// Ways through the tree of a file.
import { ts } from "./typescript.mjs";

export function allNodesIn(node) {
  return [node, ...childrenOf(node).flatMap(allNodesIn)];
}

export function childrenOf(node) {
  const children = [];
  node.forEachChild((child) => { children.push(child); });
  return children;
}

export function holds(outer, inner) {
  return outer.getSourceFile() === inner.getSourceFile() && outer.pos <= inner.pos && inner.end <= outer.end;
}

export function lineOf(node) {
  return node.getSourceFile().getLineAndCharacterOfPosition(node.getStart()).line + 1;
}

export function lastLineOf(node) {
  return node.getSourceFile().getLineAndCharacterOfPosition(node.end).line + 1;
}

/** The statement that a value stands in. A short function has only the value. */
export function statementOf(node) {
  return ts.isStatement(node) || ts.isArrowFunction(node.parent) ? node : statementOf(node.parent);
}

/** All that runs when the first statement of it runs: the statements in `{ … }` or of a `case`, or a statement alone. */
export function blockOf(statement) {
  const { parent } = statement;
  return ts.isBlock(parent) || ts.isCaseClause(parent) || ts.isDefaultClause(parent) ? parent : statement;
}

export function isInFunction(node) {
  return node.parent !== undefined && (ts.isFunctionLike(node.parent) || isInFunction(node.parent));
}

/** `book` for `function book() {}`, `const book = () => {}` and `{ book: () => {} }`. */
export function nameOf(functionNode) {
  return (functionNode.name ?? functionNode.parent.name)?.getText();
}
