import type { Block, Listing, PartMeta } from '../components/types';

export const meta: PartMeta = { course: 'fixture-course', part: 1, slug: 'broken', title: 'Broken on purpose', language: 'en', slideCount: 16 };

const listing = (lang: string, code: string): Listing => ({ lang, status: 'verified', reason: '', code });
const output = (text: string): Block => ({ lang: 'text', info: 'text', text });
const rows = (n: number) => Array.from({ length: n }, (_, i) => `row ${i + 1} of the run`).join('\n');

export const listings: Record<string, Listing> = {
  long: listing('bash', 'show rows'),
  noOutput: listing('bash', 'show rows'),
  oneLine: listing('bash', 'show rows'),
  commit: listing('bash', 'git log --oneline'),
};
export const outputs: Record<string, Block> = {
  long: output(rows(14)),
  oneLine: output('row 1'),
  commit: output('4f2a9c1 add the list'),
  status: output(rows(15)),
};
