import { expect, test } from 'vitest';
import { nextPartOf } from './nextPart';
import type { PartMeta } from './types';

const meta = (part: number, title: string): PartMeta => ({ course: 'c', part, slug: `part-${part}`, title, language: 'th', slideCount: 3 });

test('the next Part is the next built one in order, not part + 1', () => {
  expect(nextPartOf([meta(3, 'C'), meta(1, 'A')], 1)).toEqual({ part: 3, title: 'C' });
});

test('the last Part, or an unknown one, has no next Part', () => {
  expect(nextPartOf([meta(1, 'A'), meta(3, 'C')], 3)).toBeNull();
  expect(nextPartOf([meta(1, 'A')], 9)).toBeNull();
  expect(nextPartOf([], 1)).toBeNull();
});
