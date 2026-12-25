// #/check/part-NN: every slide of a Part in its final state, at 1280 × 720 and 390 × 844, measured and reported.
// The agent reads window.__reactSlidesCheck through its browser tool; a person reads the table.
import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react';
import { DeckModeContext, FrameContext } from '../components/Deck';
import type { BoxOverflow } from '../components/overflow';
import { neededHeight } from '../hooks';
import type { PartEntry } from '../parts';
import { consoleErrors } from './console';
import { budgets, idOrder } from './budgets';
import { type Finding, findings, type Frame, MIN_LABEL_PX, type Measurement, type SlideInfo } from './findings';
import { type Box, countOverlaps, type Point, strikes } from './overlap';

const FRAMES: { frame: Frame; width: number; height: number }[] = [
  { frame: 'desktop', width: 1280, height: 720 },
  { frame: 'phone', width: 390, height: 844 },
];
const WAIT_MS = 50;
const WAIT_LIMIT_MS = 10000;
/** Time for lazy illustrations, icons and auto-fit to finish after the slides appear. */
const SETTLE_MS = 400;

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

async function fontLoads(spec: string): Promise<boolean> {
  // fonts.check() is true for a family that was never declared, so ask the set to load the face instead.
  if (typeof document === 'undefined' || !document.fonts?.load) return true;
  try {
    return (await document.fonts.load(spec, 'กa')).length > 0;
  } catch {
    return false;
  }
}

/** What a code or output box wrote about itself (see `useScrolls` in components/code.tsx). */
function readOverflow(box: HTMLElement): BoxOverflow {
  const list = (value: string | undefined) => (value ? value.split(',') : []);
  return {
    hiddenRows: Number(box.dataset.hiddenRows ?? '0'),
    hiddenHighlight: list(box.dataset.hiddenHighlight).map(Number),
    wideLines: list(box.dataset.wideLines).map((entry) => {
      const [line, chars] = entry.split(':');
      return { line: line === '-' ? null : Number(line), chars: Number(chars) };
    }),
    fits: Number(box.dataset.fits ?? '0'),
  };
}

/** The labels of a slide's drawings drawn under MIN_LABEL_PX: the font size times the scale the svg is drawn at. Hidden labels do not count. */
function smallLabels(stage: HTMLElement): { px: number; text: string }[] {
  return [...stage.querySelectorAll<SVGTextElement>('svg text')]
    .filter((label) => label.getBoundingClientRect().width > 0 && (label.textContent ?? '').trim() !== '')
    .map((label) => {
      const ctm = typeof label.getScreenCTM === 'function' ? label.getScreenCTM() : null;
      const scale = ctm ? Math.hypot(ctm.a, ctm.b) : 1;
      const px = (Number.parseFloat(getComputedStyle(label).fontSize) || 16) * scale;
      return { px: Math.round(px * 10) / 10, text: (label.textContent ?? '').trim() };
    })
    .filter((label) => label.px < MIN_LABEL_PX)
    .sort((a, b) => a.px - b.px);
}

/** Points along a drawn line in screen px, about every 3 px; none when the browser cannot measure it. */
function pointsOn(line: SVGGeometryElement): Point[] {
  if (typeof line.getTotalLength !== 'function' || typeof line.getScreenCTM !== 'function') return [];
  const ctm = line.getScreenCTM();
  const length = line.getTotalLength();
  if (!ctm || !(length > 0)) return [];
  const steps = Math.min(800, Math.ceil((length * Math.hypot(ctm.a, ctm.b)) / 3));
  return Array.from({ length: steps + 1 }, (_, i) => {
    const { x, y } = line.getPointAtLength((length * i) / steps);
    return { x: ctm.a * x + ctm.c * y + ctm.e, y: ctm.b * x + ctm.d * y + ctm.f };
  });
}

/** Whether an element is drawn: a drawing hides the parts of a later step with an opacity of 0. */
function isDrawn(element: Element, root: Element): boolean {
  for (let node: Element | null = element; node && node !== root; node = node.parentElement) {
    const style = getComputedStyle(node);
    if (style.opacity === '0' || style.visibility === 'hidden' || style.display === 'none') return false;
  }
  return true;
}

/** The labels of a slide's drawings that a stroke runs through. A label with a halo (`paint-order: stroke`) is made to sit on a line. */
function struckLabels(stage: HTMLElement): string[] {
  const struck: string[] = [];
  for (const svg of stage.querySelectorAll('svg')) {
    const labels = [...svg.querySelectorAll('text')]
      .map((label) => ({ label, box: label.getBoundingClientRect() as Box, text: (label.textContent ?? '').trim() }))
      .filter(({ label, box, text }) => text !== '' && box.right > box.left && !(getComputedStyle(label).paintOrder ?? '').startsWith('stroke') && isDrawn(label, svg));
    if (labels.length === 0) continue;
    for (const line of svg.querySelectorAll<SVGGeometryElement>('path, line, polyline, polygon, rect, circle, ellipse')) {
      if (labels.every(({ text }) => struck.includes(text))) break;
      const around = line.getBoundingClientRect();
      const near = labels.filter(({ box, text }) => !struck.includes(text) && box.left <= around.right && box.right >= around.left && box.top <= around.bottom && box.bottom >= around.top);
      if (near.length === 0 || line.closest('defs, marker, clipPath, mask') || getComputedStyle(line).stroke === 'none' || !isDrawn(line, svg)) continue;
      const points = pointsOn(line);
      for (const { box, text } of near) if (strikes(box, points)) struck.push(text);
    }
  }
  return struck;
}

/** The drawings of a slide that run past its bottom or right edge, where a slide that does not scroll cuts them off. */
function cutDrawings(slide: HTMLElement): { bottom: number; right: number }[] {
  const overflow = getComputedStyle(slide).overflowY;
  if (overflow === 'auto' || overflow === 'scroll') return [];
  const edge = slide.getBoundingClientRect();
  return [...slide.querySelectorAll('svg')]
    .filter((svg) => !svg.parentElement?.closest('svg'))
    .map((svg) => {
      const box = svg.getBoundingClientRect();
      return { bottom: Math.max(0, Math.round(box.bottom - edge.bottom)), right: Math.max(0, Math.round(box.right - edge.right)) };
    })
    .filter((cut) => cut.bottom > 1 || cut.right > 1);
}

/** The Anatomy pieces of a slide whose text runs onto a second line inside the piece's box (a piece is a flex item, so it grows taller). */
function splitPieces(stage: HTMLElement): number[] {
  return [...stage.querySelectorAll<HTMLElement>('.rs-anatomy-strip [data-piece-n]')]
    .filter((piece) => {
      const style = getComputedStyle(piece);
      const px = (value: string) => Number.parseFloat(value) || 0;
      const line = px(style.lineHeight) || (px(style.fontSize) || 16) * 1.2;
      const text = piece.getBoundingClientRect().height - px(style.paddingTop) - px(style.paddingBottom) - px(style.borderTopWidth) - px(style.borderBottomWidth);
      return text > line * 1.5;
    })
    .map((piece) => Number(piece.dataset.pieceN));
}

function measure(root: HTMLElement): Measurement[] {
  const out: Measurement[] = [];
  for (const frameEl of root.querySelectorAll<HTMLElement>('[data-frame]')) {
    const frame = frameEl.dataset.frame as Frame;
    for (const stage of frameEl.querySelectorAll<HTMLElement>('[data-check-slide]')) {
      const slide = stage.querySelector<HTMLElement>('.rs-slide');
      const outside = [...stage.querySelectorAll<HTMLElement>('[data-out-of-canvas]')].flatMap((el) => (el.dataset.outOfCanvas ?? '').split(','));
      out.push({
        slide: stage.dataset.checkSlide ?? '',
        frame,
        prose: slide
          ? [{ scrollW: slide.scrollWidth, clientW: slide.clientWidth, scrollH: neededHeight(slide), clientH: slide.clientHeight, fit: Number(slide.dataset.fit ?? '1') }]
          : [],
        blocks: [...stage.querySelectorAll<HTMLElement>('[data-scrolls="true"], [data-scrolls-x="true"]')].map(readOverflow),
        codeRows: stage.querySelectorAll('.rs-codeblock .rs-row').length,
        highlightedRows: stage.querySelectorAll('.rs-codeblock .rs-hl').length,
        textOverlaps: [...stage.querySelectorAll('svg')].reduce((sum, svg) => sum + countOverlaps([...svg.querySelectorAll('text')].map((label) => label.getBoundingClientRect())), 0),
        struckLabels: struckLabels(stage),
        outOfCanvas: [...new Set(outside.filter(Boolean))],
        fallback: stage.querySelector('[data-fallback]') !== null,
        clippedText: [...stage.querySelectorAll<HTMLElement>('.rs-panel, .rs-takeaway')]
          .filter((el) => el.scrollWidth > el.clientWidth + 1)
          .map((el) => ({ where: el.classList.contains('rs-panel') ? 'a Compare panel' : 'the takeaway', scrollW: el.scrollWidth, clientW: el.clientWidth })),
        clippedDrawings: slide ? cutDrawings(slide) : [],
        splitPieces: splitPieces(stage),
        smallLabels: smallLabels(stage),
        hiddenOutput: stage.querySelector('[data-hidden-output]') !== null,
      });
    }
  }
  return out;
}

/**
 * The prose a reader has to take in: the title and the text beside the picture. Left out: code and its output, the
 * code line of an Anatomy strip, the template's own field labels (an Error slide's "symptom", "cause", "fix"), and the
 * links of a Sources slide, a list to follow later that may name each source in full.
 */
function proseText(slide: HTMLElement): string {
  const parts = [...slide.querySelectorAll<HTMLElement>('.rs-title, .rs-prose')].map((el) => {
    const copy = el.cloneNode(true) as HTMLElement;
    for (const skip of copy.querySelectorAll('pre, .rs-codeblock, .rs-output, .rs-block, .rs-anatomy-strip, .rs-label, .rs-source-list')) skip.remove();
    return copy.textContent ?? '';
  });
  return parts.join(' ').replace(/\s+/g, ' ').trim();
}

/** Commit hashes in a text: 7 to 40 hex digits with both a digit and a letter, so a plain number or word is not one. */
const hashesIn = (elements: Iterable<Element>): string[] =>
  [...elements].flatMap((element) => (element.textContent ?? '').match(/(?<![\w-])(?=[a-f]*\d)(?=\d*[a-f])[0-9a-f]{7,40}(?![\w-])/g) ?? []);

/** One entry per slide, read from the desktop layout. */
function readSlides(root: HTMLElement): SlideInfo[] {
  const frame = root.querySelector<HTMLElement>('[data-frame="desktop"]');
  if (!frame) return [];
  return [...frame.querySelectorAll<HTMLElement>('[data-check-slide]')].map((stage) => {
    const slide = stage.querySelector<HTMLElement>('.rs-slide');
    const phase = slide?.dataset.phase;
    const revisit = stage.querySelector<HTMLElement>('[data-revisit]')?.dataset.revisit;
    const answer = slide?.querySelector('[data-field="answer"]');
    return {
      id: stage.dataset.checkSlide ?? '',
      section: slide?.dataset.section ?? '',
      ...(phase ? { phase: phase as SlideInfo['phase'] } : {}),
      divider: slide?.classList.contains('rs-divider') ?? false,
      title: slide?.querySelector('.rs-title')?.textContent?.trim() ?? '',
      chars: slide ? proseText(slide).length : 0,
      idRefs: slide ? (proseText(slide).match(/(?<![\d-])\d+-\d{3}(?![\d-])/g) ?? []) : [],
      lint: [...stage.querySelectorAll<HTMLElement>('[data-lint]')].map((el) => el.dataset.lint ?? ''),
      question: stage.querySelector('[data-field="question"]') !== null,
      choices: stage.querySelectorAll('.rs-choices > li').length,
      ...(revisit !== undefined ? { revisit } : {}),
      ...(slide && answer ? { answer: proseText(slide) } : {}),
      hashes: hashesIn(stage.querySelectorAll('pre, .rs-command code')),
      drawnHashes: hashesIn(stage.querySelectorAll('svg text')),
    };
  });
}

export function CheckPage({ entry }: { entry: PartEntry }) {
  const Part = useMemo(() => lazy(entry.load), [entry]);
  const root = useRef<HTMLDivElement>(null);
  const [result, setResult] = useState<Finding[] | null>(null);
  const [slideList, setSlideList] = useState<SlideInfo[] | null>(null);
  const part = entry.meta.part;
  const course = entry.meta.course;

  useEffect(() => {
    let cancelled = false;
    window.__reactSlidesCheck = { course, part, done: false, findings: [], measurements: [], slides: [] };
    (async () => {
      const expected = entry.meta.slideCount * FRAMES.length;
      for (let waited = 0; waited < WAIT_LIMIT_MS; waited += WAIT_MS) {
        if ((root.current?.querySelectorAll('[data-check-slide]').length ?? 0) >= expected) break;
        await sleep(WAIT_MS);
      }
      await document.fonts?.ready;
      const fonts = { mali: await fontLoads('16px Mali'), mono: await fontLoads('16px "JetBrains Mono"') };
      await sleep(SETTLE_MS);
      if (cancelled || !root.current) return;
      const measurements = measure(root.current);
      const slides = readSlides(root.current);
      const budget = [...budgets(slides, entry.meta.language), ...idOrder(slides, part)];
      const all = findings(measurements, fonts, consoleErrors());
      const found = [...all.filter((f) => f.level === 'problem'), ...budget.filter((f) => f.level === 'problem'), ...all.filter((f) => f.level === 'note'), ...budget.filter((f) => f.level === 'note')];
      setResult(found);
      setSlideList(slides);
      window.__reactSlidesCheck = { course, part, done: true, findings: found, measurements, slides };
    })();
    return () => {
      cancelled = true;
    };
  }, [entry, course, part]);

  return (
    <div className="rs-check" ref={root} data-done={result === null ? "false" : "true"}>
      <h1>
        Check · Part {part} · {entry.meta.title}
      </h1>
      <table className="rs-check-table" data-findings>
        <caption>findings</caption>
        <thead>
          <tr>
            <th>slide</th>
            <th>frame</th>
            <th>kind</th>
            <th>level</th>
            <th>detail</th>
          </tr>
        </thead>
        <tbody>
          {result === null ? (
            <tr>
              <td colSpan={5}>checking…</td>
            </tr>
          ) : result.length === 0 ? (
            <tr>
              <td colSpan={5}>no findings</td>
            </tr>
          ) : (
            result.map((f, index) => (
              <tr key={index} data-level={f.level}>
                <td>{f.slide}</td>
                <td>{f.frame}</td>
                <td>{f.kind}</td>
                <td>{f.level}</td>
                <td>{f.detail}</td>
              </tr>
            ))
          )}
        </tbody>
      </table>
      <table className="rs-check-table" data-slides>
        <caption>slides</caption>
        <thead>
          <tr>
            <th>slide</th>
            <th>section</th>
            <th>phase</th>
            <th>title</th>
            <th>chars</th>
          </tr>
        </thead>
        <tbody>
          {(slideList ?? []).map((slide) => (
            <tr key={slide.id}>
              <td>{slide.id}</td>
              <td>{slide.section}</td>
              <td>{slide.divider ? 'divider' : (slide.phase ?? '')}</td>
              <td>{slide.title}</td>
              <td>{slide.chars}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <DeckModeContext.Provider value="check">
        <div className="rs-check-frames">
          {FRAMES.map(({ frame, width, height }) => (
            <section key={frame} className="rs-check-frame" data-frame={frame}>
              <h2>
                {frame} · {width} × {height}
              </h2>
              <FrameContext.Provider value={frame}>
                <Suspense fallback={null}>
                  <Part />
                </Suspense>
              </FrameContext.Provider>
            </section>
          ))}
        </div>
      </DeckModeContext.Provider>
    </div>
  );
}
