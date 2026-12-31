// Ways through the tree of a file.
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
