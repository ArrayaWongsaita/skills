// The readability rules of a Part and the order of its slide ids, from what the check page read off its slides. Pure, so the rules are
// tested without a browser. The id check lives here, not in a file of its own: scaffold.py adds only missing files to an existing course,
// and a new file that needs this version of findings.ts would break the build of a course made before it.
import type { Phase } from '../components/types';
import type { Finding, SlideInfo } from './findings';

/** Every number a budget uses is here and nowhere else; part-slides' plan-list brief quotes them.
 *  There is no limit on how many slides a topic, the Opening or a Part may have: a limit made agents squeeze a topic or skip an
 *  explanation to pass the check. A topic past TOPIC_NOTE_FROM only gets a note asking whether it holds two topics. */
export const TOPIC_NOTE_FROM = 12;
export const PROSE_MAX_THAI = 320;
export const PROSE_MAX_OTHER = 440;

const PHASES: Phase[] = ['know', 'parts', 'example', 'watchout', 'check'];
const NOT_TOPICS = ['Opening', 'Closing'];

const problem = (slide: string, detail: string): Finding => ({ slide, frame: '', kind: 'budget', level: 'problem', detail });

/** A slide's text that names a slide by its id: the learner sees only a page number, so the id points nowhere. */
function slideIds(slides: SlideInfo[]): Finding[] {
  const ids = new Set(slides.map((s) => s.id));
  return slides.flatMap((s) => {
    const named = (s.idRefs ?? []).filter((id) => ids.has(id));
    return named.length === 0 ? [] : [{ slide: s.id, frame: '', kind: 'slide-id' as const, level: 'problem' as const, detail: `the text names slide ${named.join(', ')}: the learner cannot see ids; say what it is, or show it again` }];
  });
}

const broken = (slide: string, detail: string): Finding => ({ slide, frame: '', kind: 'broken-ref', level: 'problem', detail });
/** A choice named by a number, in Thai or English. */
const NUMBERED_CHOICE = /(?:ข้อ|ตัวเลือก|\b(?:choice|option|item|answer))\s*[(#]?\s*(\d+)(?![\d.]*\d)/i;

/** What a slide names and is not there: what its layout reported (`lint`), an Answer's `revisit`, and a choice named by number when choices are lettered. */
function brokenRefs(slides: SlideInfo[]): Finding[] {
  const found: Finding[] = [];
  const byId = new Map(slides.map((slide) => [slide.id, slide]));
  slides.forEach((slide, index) => {
    for (const problem of slide.lint ?? []) found.push(broken(slide.id, problem));
    if (slide.revisit !== undefined) {
      const target = byId.get(slide.revisit);
      if (!target) found.push(broken(slide.id, `\`revisit\` names ${slide.revisit}, which is not a slide of this Part`));
      else if (target.question || target.id === slide.id) found.push(broken(slide.id, `\`revisit\` sends the learner back to ${target.id === slide.id ? 'this slide' : 'the question'}: name the slide that explains the answer`));
    }
    const choices = slides[index - 1]?.choices ?? 0;
    const named = slide.answer !== undefined && choices > 0 ? NUMBERED_CHOICE.exec(slide.answer) : null;
    if (named && Number(named[1]) >= 1 && Number(named[1]) <= choices) {
      found.push(broken(slide.id, `the answer says "${named[0]}", but choices are lettered: write ${String.fromCharCode(96 + Number(named[1]))}`));
    }
  });
  return found;
}

/** A commit hash in a drawing that no code or output of the Part shows, in a Part that shows some: most often left from an earlier run. */
function unknownHashes(slides: SlideInfo[]): Finding[] {
  const shown = slides.flatMap((slide) => slide.hashes ?? []);
  if (shown.length === 0) return [];
  const known = (hash: string) => shown.some((other) => other.startsWith(hash) || hash.startsWith(other));
  return slides.flatMap((slide) => {
    const lost = [...new Set((slide.drawnHashes ?? []).filter((hash) => !known(hash)))];
    return lost.length === 0 ? [] : [{ slide: slide.id, frame: '', kind: 'unknown-hash' as const, level: 'problem' as const, detail: `a drawing shows ${lost.join(', ')}, which is in no code or output of this Part: use the hash of the run the slides show` }];
  });
}

export function budgets(slides: SlideInfo[], language: string): Finding[] {
  const found: Finding[] = [];
  const proseMax = language === 'th' ? PROSE_MAX_THAI : PROSE_MAX_OTHER;

  for (const slide of slides) {
    if (slide.chars > proseMax) found.push(problem(slide.id, `the text is ${slide.chars} characters, over the ${proseMax} a slide may hold: split it into two slides`));
  }

  const sections = new Map<string, SlideInfo[]>();
  for (const slide of slides) sections.set(slide.section, [...(sections.get(slide.section) ?? []), slide]);

  const topics = [...sections.keys()].filter((section) => !NOT_TOPICS.includes(section));
  for (const [section, inSection] of sections) {
    if (NOT_TOPICS.includes(section)) continue;
    if (inSection.length > TOPIC_NOTE_FROM) {
      found.push({ slide: inSection[TOPIC_NOTE_FROM].id, frame: '', kind: 'budget', level: 'note', detail: `topic "${section}" has ${inSection.length} slides: does it hold two topics? If so, make it two Parts` });
    }
    // A Part of one topic needs no divider: its cover names the topic.
    if (topics.length > 1 && !inSection[0].divider) found.push(problem(inSection[0].id, `topic "${section}" does not start with its divider`));
    let before: Phase | undefined;
    for (const slide of inSection) {
      if (!slide.phase) continue;
      if (before && PHASES.indexOf(slide.phase) < PHASES.indexOf(before)) found.push(problem(slide.id, `phase ${slide.phase} comes after ${before}; the order is ${PHASES.join(', ')}`));
      before = slide.phase;
    }
  }

  return [...found, ...slideIds(slides), ...brokenRefs(slides), ...unknownHashes(slides)];
}

const idProblem = (slide: string, detail: string): Finding => ({ slide, frame: '', kind: 'id-order', level: 'problem', detail });

/** Each slide, in file order, whose id is not `<part>-<nnn>` or is not greater than the valid id just before it, so one moved slide is one finding. */
export function idOrder(slides: SlideInfo[], part: number): Finding[] {
  const found: Finding[] = [];
  const shape = new RegExp(`^${part}-(\\d{3})$`);
  let previous: { id: string; n: number } | undefined;
  for (const { id } of slides) {
    const match = shape.exec(id);
    if (!match) {
      found.push(idProblem(id, `id "${id}" is not ${part}-<nnn>: number the slides of Part ${part} as ${part}-001, ${part}-002, …`));
      continue;
    }
    const n = Number(match[1]);
    if (previous && n <= previous.n) found.push(idProblem(id, `id ${id} comes after ${previous.id} in the file: renumber the slides so the ids run in the order the slides run`));
    previous = { id, n };
  }
  return found;
}
