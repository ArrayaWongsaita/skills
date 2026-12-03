import { expect, test } from 'vitest';
import css from './base.css?raw';

const rule = (selector: string): string => {
  const start = css.indexOf(`${selector} {`);
  expect(start, `${selector} is in base.css`).toBeGreaterThanOrEqual(0);
  return css.slice(start, css.indexOf('}', start));
};

test('a divider title is set in the text font, which has Thai, not the mono font, which does not', () => {
  // JetBrains Mono has no Thai glyphs: a Thai title in it shows its vowels and tone marks pulled apart.
  expect(rule('.rs-divider .rs-title')).not.toContain('var(--rs-mono)');
  expect(css).toMatch(/--rs-font: 'Mali'/);
});

test('reduced motion stops every entry animation, so a screenshot never catches a slide mid-draw', () => {
  const start = css.indexOf('@media (prefers-reduced-motion: reduce)');
  const reduced = css.slice(start, css.indexOf('\n}\n', start));
  expect(reduced).toContain('.rs-illustration.rs-draw-in path[pathLength]');
});

test('a divider title leaves room for Thai marks above and below its lines', () => {
  // At 1.1 a Thai title's tone marks touch the kicker above it and the line above them.
  const lineHeight = Number(rule('.rs-divider .rs-title').match(/line-height: ([\d.]+)/)?.[1]);
  expect(lineHeight).toBeGreaterThanOrEqual(1.25);
});

test('on a phone a run wraps, so the end of a long line (a test name) stays in view', () => {
  expect(rule('.rs-phone .rs-output pre')).toContain('white-space: pre-wrap');
});

test('a run wraps on a desktop too, so a long line (a compiler error) is read in full instead of cut at the edge', () => {
  // The last `.rs-output pre` rule is the one that wins over the shared `.rs-code, .rs-output pre` rule above it.
  const start = css.lastIndexOf('\n.rs-output pre {');
  const own = css.slice(start, css.indexOf('}', start));
  expect(own).toContain('white-space: pre-wrap');
  expect(own).toContain('overflow-wrap: anywhere');
});

test('a code box, a run and the copy button keep a transparent border of the same width, so the hand-drawn outline replaces it without moving anything', () => {
  expect(rule('.rs-code')).toContain('border: 1.5px solid transparent');
  const start = css.lastIndexOf('\n.rs-output pre {');
  expect(css.slice(start, css.indexOf('}', start))).toContain('border: 1.5px solid transparent');
  expect(rule('.rs-copy')).toContain('border: 1.5px solid transparent');
  expect(rule('.rs-outline')).toContain('pointer-events: none');
});

test('a hand-drawn frame has no size until it is measured, so an svg default size never spills out of a small box', () => {
  const frame = rule('.rs-frame');
  expect(frame).toContain('width: 0');
  expect(frame).toContain('height: 0');
  expect(rule('.rs-notice')).toContain('position: relative');
  expect(rule('.rs-panel')).toContain('position: relative');
});

test('the mono font falls back to the text font, so Thai in code or an Anatomy strip is drawn in Mali, not in a system monospace face', () => {
  // JetBrains Mono has no Thai glyphs: each Thai character takes the next family in the stack that has it.
  const mono = css.match(/--rs-mono:\s*([^;]+);/)?.[1] ?? '';
  const families = mono.split(',').map((family) => family.trim());
  expect(families[0]).toBe("'JetBrains Mono'");
  expect(families.indexOf("'Mali'")).toBeGreaterThan(0);
  expect(families.indexOf("'Mali'")).toBeLessThan(families.indexOf('ui-monospace'));
});
