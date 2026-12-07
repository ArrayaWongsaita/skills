import { expect, test } from 'vitest';
import { budgets, idOrder } from './budgets';
import type { SlideInfo } from './findings';

let n = 0;
const slide = (section: string, over: Partial<SlideInfo> = {}): SlideInfo => ({ id: `1-${String(++n).padStart(3, '0')}`, section, divider: false, title: 't', chars: 40, ...over });
const divider = (section: string) => slide(section, { divider: true });
const topic = (section: string, phases: SlideInfo['phase'][]): SlideInfo[] => [divider(section), ...phases.map((phase) => slide(section, { phase }))];

const kinds = (found: ReturnType<typeof budgets>) => found.map((f) => `${f.slide}|${f.level}|${f.kind}`);

test('a topic has no slide limit: nine slides, twenty slides, none is a problem', () => {
  const phases: SlideInfo['phase'][] = ['know', 'know', 'parts', 'parts', 'parts', 'parts', 'example', 'watchout'];
  expect(budgets(topic('ML', phases), 'th')).toEqual([]);
  const long: SlideInfo['phase'][] = ['know', ...Array<SlideInfo['phase']>(8).fill('parts'), ...Array<SlideInfo['phase']>(10).fill('example')];
  expect(budgets(topic('ML', long), 'th').filter((f) => f.level === 'problem')).toEqual([]);
});

test('a topic past twelve slides is a note that asks whether it holds two topics, never a problem', () => {
  const twelve = topic('ML', Array<SlideInfo['phase']>(11).fill('parts'));
  expect(twelve).toHaveLength(12);
  expect(budgets(twelve, 'th')).toEqual([]);
  const thirteen = [...twelve, slide('ML', { phase: 'example' })];
  const found = budgets(thirteen, 'th');
  expect(found).toHaveLength(1);
  expect(found[0]).toMatchObject({ slide: thirteen[12].id, kind: 'budget', level: 'note' });
  expect(found[0].detail).toContain('two');
});

test('the Opening and the Part have no slide limit either', () => {
  const opening = Array.from({ length: 6 }, () => slide('Opening'));
  expect(budgets(opening, 'th')).toEqual([]);
  const many: SlideInfo[] = [];
  for (let t = 0; t < 20; t++) many.push(...topic(`T${t}`, ['know', 'parts', 'example']));
  expect(many.length).toBeGreaterThan(60);
  expect(budgets(many, 'th')).toEqual([]);
});

test('prose over 320 characters is a problem in Thai, and fine in English up to 440', () => {
  const long = slide('Opening', { chars: 321 });
  expect(kinds(budgets([long], 'th'))).toEqual([`${long.id}|problem|budget`]);
  expect(budgets([slide('Opening', { chars: 320 })], 'th')).toEqual([]);
  expect(budgets([slide('Opening', { chars: 440 })], 'en')).toEqual([]);
  expect(budgets([slide('Opening', { chars: 441 })], 'en')).toHaveLength(1);
});

test('phases out of order name only the slide that breaks the order', () => {
  const slides = topic('ML', ['know', 'parts', 'example', 'parts']);
  const found = budgets(slides, 'th');
  expect(found).toHaveLength(1);
  expect(found[0].slide).toBe(slides[4].id);
  expect(found[0].detail).toContain('parts');
});

test('one misplaced slide does not flag the slides after it', () => {
  const slides = topic('ML', ['parts', 'know', 'know', 'know']);
  expect(budgets(slides, 'th').map((f) => f.slide)).toEqual([slides[2].id]);
});

test('a divider has no phase and does not break the order', () => {
  expect(budgets(topic('ML', ['know', 'parts']), 'th')).toEqual([]);
});

test('a Part with two or more topics needs each topic to start with its divider', () => {
  const headless = [slide('ML', { phase: 'know' }), slide('ML', { phase: 'parts' })];
  const found = budgets([...headless, ...topic('SQL', ['know'])], 'th');
  expect(kinds(found)).toEqual([`${headless[0].id}|problem|budget`]);
});

test('a Part of one topic needs no divider: the cover names the topic', () => {
  const only = [slide('ML', { phase: 'know' }), slide('ML', { phase: 'parts' })];
  expect(budgets([slide('Opening'), ...only, slide('Closing')], 'th')).toEqual([]);
});

test('a slide with no phase inside a topic does not break the order', () => {
  const slides = [divider('ML'), slide('ML', { phase: 'know' }), slide('ML'), slide('ML', { phase: 'parts' })];
  expect(budgets(slides, 'th')).toEqual([]);
});

test('a Part with only an Opening and a Closing has no findings', () => {
  expect(budgets([slide('Opening'), slide('Opening'), slide('Closing'), slide('Closing')], 'th')).toEqual([]);
});

// Slide ids run in the order the slides run.
const ids = (...list: string[]): SlideInfo[] => list.map((id) => ({ id, section: 'Topic', divider: false, title: 't', chars: 10 }));
const flagged = (found: ReturnType<typeof idOrder>) => found.map((f) => f.slide);

test('ids that ascend have no findings, gaps included', () => {
  expect(idOrder(ids('1-001', '1-002', '1-010'), 1)).toEqual([]);
});

test('a slide whose id is not greater than the one before is reported, and only that slide', () => {
  expect(flagged(idOrder(ids('3-014', '3-016', '3-015', '3-017'), 3))).toEqual(['3-015']);
});

test('one slide moved far ahead is one finding, not one for every slide after it', () => {
  expect(flagged(idOrder(ids('1-001', '1-009', '1-002', '1-003'), 1))).toEqual(['1-002']);
});

test('a repeated id is reported', () => {
  expect(flagged(idOrder(ids('1-001', '1-002', '1-002'), 1))).toEqual(['1-002']);
});

test.each(['1-5', 'x', '2-005', '1-0001', ''])('an id that is not <part>-<nnn> for this Part is reported: "%s"', (bad) => {
  expect(idOrder(ids('1-001', bad, '1-003'), 1)).toEqual([expect.objectContaining({ slide: bad, frame: '', kind: 'id-order', level: 'problem' })]);
});

test('the detail names the slide before and says to renumber', () => {
  const [finding] = idOrder(ids('1-002', '1-001'), 1);
  expect(finding).toMatchObject({ slide: '1-001', kind: 'id-order', level: 'problem' });
  expect(finding.detail).toMatch(/1-001.*1-002.*renumber/);
});

test('an empty Part has no findings', () => {
  expect(idOrder([], 1)).toEqual([]);
});

test('a slide that names another slide by its id is a problem, since the learner never sees ids', () => {
  const first = slide('Opening');
  const second = slide('Opening', { idRefs: [first.id] });
  expect(kinds(budgets([first, second], 'th'))).toEqual([`${second.id}|problem|slide-id`]);
});

test('digits that look like an id but name no slide of the Part are not reported', () => {
  expect(budgets([slide('Opening', { idRefs: ['1-900'] })], 'th')).toEqual([]);
});
