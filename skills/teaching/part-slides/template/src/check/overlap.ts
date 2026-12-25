// Drawn labels that sit on top of each other: the check page counts them, since a build and a text check cannot see it.
export type Box = { left: number; top: number; right: number; bottom: number };

/** Share of the smaller label that must be covered before two labels count as overlapping: a grazing edge is not one. */
const COVERED = 0.25;

const area = (box: Box) => Math.max(0, box.right - box.left) * Math.max(0, box.bottom - box.top);

/** The number of pairs of labels where one covers at least a quarter of the other. A label with no size (not drawn) is ignored. */
export function countOverlaps(boxes: Box[]): number {
  const drawn = boxes.filter((box) => area(box) > 0);
  let pairs = 0;
  for (let i = 0; i < drawn.length; i++) {
    for (let j = i + 1; j < drawn.length; j++) {
      const a = drawn[i]!;
      const b = drawn[j]!;
      const shared = area({ left: Math.max(a.left, b.left), top: Math.max(a.top, b.top), right: Math.min(a.right, b.right), bottom: Math.min(a.bottom, b.bottom) });
      if (shared > 0 && shared / Math.min(area(a), area(b)) >= COVERED) pairs += 1;
    }
  }
  return pairs;
}

export type Point = { x: number; y: number };

/** The part of a label's box that its letters fill: the box has room above and below them, and a hand-drawn line wobbles by a pixel or two. */
const LETTERS = { x: 0.04, y: 0.28 };

/** Whether a drawn line passes through the letters of a label. `points` are taken along the line, closer together than a letter is tall. */
export function strikes(label: Box, points: Point[]): boolean {
  if (area(label) === 0) return false;
  const dx = (label.right - label.left) * LETTERS.x;
  const dy = (label.bottom - label.top) * LETTERS.y;
  return points.some(({ x, y }) => x > label.left + dx && x < label.right - dx && y > label.top + dy && y < label.bottom - dy);
}
