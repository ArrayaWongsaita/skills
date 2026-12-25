import { expect, test } from 'vitest';
import { countOverlaps, strikes } from './overlap';

const box = (left: number, top: number, right: number, bottom: number) => ({ left, top, right, bottom });

test('two labels one on top of the other are one overlap', () => {
  expect(countOverlaps([box(0, 100, 80, 120), box(0, 112, 80, 132)])).toBe(1);
});

test('labels that are apart, or only touch, do not overlap', () => {
  expect(countOverlaps([box(0, 100, 80, 120), box(0, 120, 80, 140), box(0, 150, 80, 170)])).toBe(0);
});

test('a small graze of an edge is not an overlap, but a quarter of the smaller label is', () => {
  expect(countOverlaps([box(0, 0, 100, 20), box(0, 18, 100, 38)])).toBe(0); // 10 % of the label
  expect(countOverlaps([box(0, 0, 100, 20), box(0, 14, 100, 34)])).toBe(1); // 30 %
});

test('a label that is not drawn (no size) is ignored, and every pair is counted once', () => {
  expect(countOverlaps([box(0, 0, 0, 0), box(0, 0, 80, 20)])).toBe(0);
  expect(countOverlaps([box(0, 0, 80, 20), box(0, 5, 80, 25), box(0, 10, 80, 30)])).toBe(3);
});

const label = { left: 100, top: 100, right: 200, bottom: 120 };
const along = (x1: number, y1: number, x2: number, y2: number) => Array.from({ length: 41 }, (_, i) => ({ x: x1 + ((x2 - x1) * i) / 40, y: y1 + ((y2 - y1) * i) / 40 }));

test('a line through the letters of a label strikes it, across or down', () => {
  expect(strikes(label, along(50, 110, 250, 110))).toBe(true);
  expect(strikes(label, along(150, 60, 150, 160))).toBe(true);
});

test('a line that passes above, under or beside a label, or grazes its box, does not strike it', () => {
  expect(strikes(label, along(50, 98, 250, 98))).toBe(false);
  expect(strikes(label, along(50, 118, 250, 118))).toBe(false); // an underline
  expect(strikes(label, along(201, 60, 201, 160))).toBe(false);
  expect(strikes({ left: 0, top: 0, right: 0, bottom: 0 }, along(0, 0, 0, 0))).toBe(false);
});
