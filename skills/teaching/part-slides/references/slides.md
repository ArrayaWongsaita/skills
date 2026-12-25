# Writing the slides of a Part

Read this when the plan is approved, before you write the Part's files.

A Part is written as typed React, directly, in the course's app (`<web>` is `<course_dir>/web`). The slides are the single source: a change to a slide is an edit to one element of one file. Write what the plan says, no more, and keep the slide ids and the order of the plan. When the phase order forces you to move a slide the plan put elsewhere, renumber the slides so the ids still run in file order, update every `revisit` that names a renumbered id, renumber the plan rows the same way, and tell the user which rows moved. The check page reports an id that does not run in order.

## The files

- `<web>/src/parts/part-NN.tsx`: the slides, as direct children of `<Deck>`, each with its `id`.
- `<web>/src/parts/part-NN.data.ts`: `meta`, and the code the slides show (`listings`) with its real output (`outputs`).
- `<web>/src/visuals/part-NN.tsx`: the Part's own drawings, one exported component each. Create the folder when you need it.

`scaffold.py` made the first two with an Opening cover. Replace the cover's text and add the slides. Import everything a slide needs from `'../components'`.

```tsx
import { B, Cover, Deck, Explain, Steps, Topic } from '../components';
import { Strip } from '../visuals/part-01';
import { listings, meta, outputs } from './part-01.data';

export default function Part01() {
  return (
    <Deck meta={meta} diagrams={{}} listings={listings} outputs={outputs}>
      <Cover id="1-001" section="Opening" title={<>…</>} body={<>…</>} />
      <Topic id="1-002" section="Topic name" title={<>Topic name</>} body={<>one-line tagline</>} />
      <Explain id="1-003" section="Topic name" phase="know" title={<>…</>} body={<>… <B>key word</B> …</>} visual={<Strip highlight={1} />} />
    </Deck>
  );
}
```

Every slide has `id` (`<part>-<nnn>`, in order), `section` (`"Opening"`, `"Closing"`, or the topic's name: it is named in the small muted line at the top of the slide and is how the check page groups slides) and, inside a topic, `phase` (`know`, `parts`, `example`, `check`: it is shown under the place line, with `n/m` when the phase has several slides). Text is JSX: `<>…</>`, with `<B>` for bold, `<I>`, `<C>` for inline code and `<A href>`; use `<P>`, `<Ul>`, `<Ol>`, `<Li>` for blocks. After adding or removing slides run `scaffold.py <course_dir> --sync-count N`, which keeps `meta.slideCount` equal to the number of slides: the check page waits for that many.

## The layouts

Required props are first; optional ones are marked `?`. `visual` takes a figure, your own drawing or any node.

| Layout | Props | Use |
|---|---|---|
| `Cover` | `title`, `body?`, `visual?` | the Part's first slide |
| `Topic` | `title`, `body?`, `visual?` | a topic's divider: the name large, an optional tagline and the topic's picture (the drawing its `know` slide draws in full), nothing else |
| `Focus` | `title`, `body`, `visual?` | one point or a hook |
| `Explain` | `title`, `body`, `visual?` | the default explanation |
| `Steps` | `title`, `items` (2–6), `visual?`, `start?` (the number of the first item, for the second slide of a how-to that went over two) | a process or a list of parts |
| `Compare` | `title`, `left`, `right`, `takeaway`, `leftBlocks?`, `rightBlocks?`, `visual?` | two things side by side; with a `visual`, the topic's picture beside them (keep each side to a sentence or two, and leave code for a slide of its own) |
| `Anatomy` | `title`, `pieces`, `items` (2–6), `body?`, `notice?` | a call or a formula in numbered pieces |
| `Example` | `title`, `body`, `snippet`, `lines?`, `highlight?`, `notice?` | code with its output |
| `Code` | `title`, `body`, `snippet`, `lines?`, `highlight?`, `notice?` | code alone |
| `Output` | `title`, `body`, `snippet`, `command?`, `notice?` | an output alone; `command` is the line that printed it, shown above it with a copy button |
| `Error` | `title`, `cause`, `fix`, `symptom?`, `blocks?`, `visual?` | a mistake, its cause and its fix; with a `visual` it is a two-column slide, so leave the code for the next slide |
| `Question`, `Answer` | `question`, `body`, `items?` · `answer`, `why`, `revisit` | a prediction or a review. The choices in `items` are lettered a, b, c on the slide, so the answer says "b", never "2"; `revisit` names the slide that explains the answer, never the question |
| `Summary` | `title`, `items`, `visual?` | the Closing's summary |
| `Sources` | `title`, `items` (`<A href>` links) | the last slide |
| `Objectives` | `title`, `items`, `visual?` | what the learner will be able to do |

Also in the template and not used by this flow: `Setup`, `Terms`, `Practice`, `MapSlide`, `Assemble` (they belong to the old course pipeline), and `Field`, the wrapper the layouts use for their text.

`Anatomy`: `pieces` is the line cut into `{ text, n? }`: the pieces joined must equal the line exactly, and a piece with `n` has its number on the line and in the legend `items[n-1]`. Pieces without `n` are plain text between them. A piece wider than the screen wraps inside its box, which is harder to read: keep each piece to about 25 characters, which fit on one line on a phone, and cut a longer call into more pieces (the object, the method, each argument). The code in the strip does not count toward the slide's text.

## Pictures

A picture earns its place: it shows the thing, it does not decorate. Choose in this order:

1. **A figure,** when the idea has one of these shapes (they take plain labels and draw themselves): `Flow` (steps in order), `Pipeline` (stages with a note each), `Nested` (a set inside a set), `Cells` (a row of values with positions and pointers), `Bars` (a few numbers compared), `Network` (layers of nodes), `Cycle` (a loop). `highlight` marks the one element the slide is about.
2. **Your own drawing,** in `src/visuals/part-NN.tsx`, from the sketch primitives `SketchRect`, `SketchEllipse`, `SketchLine`, `SketchPath`, `SketchArrow` (each takes a fixed `seedKey`, `stroke`, and optionally `strokeWidth`, `fill`, `fillStyle`, `fillOpacity`, `dashed`, and `draw` to draw it in as a build step), plain `<text>` and `<g>`, with `roleColour('primary' | 'secondary' | 'accent' | 'success' | 'warning' | 'danger' | 'neutral')` for colours.
3. **An image file** the user supplies, in `src/assets/images/part-NN/<name>.png`, shown by a node you write.

Rules for a drawing:
- `<svg viewBox="0 0 460 330">` (or similar) with the class name `rs-figure`, so it scales to the picture column; keep 12 units clear at every edge.
- Text at `fontSize` 16 or more. On a phone a drawing is about 360 px wide, so a label is drawn at `fontSize × 360 / <viewBox width>` px: 16 in a 460-wide viewBox is 12.5 px, the smallest the check page leaves without a `small-label` note; a wider viewBox needs larger text. No two labels closer than the width of the longer one. A label names a thing; it does not explain.
- A `fill` without a `fillStyle` is a pale tint that a label can sit on: mark a highlight with it and a thicker stroke. Never put a label on a hachure fill: its lines cross the text. Use `fillStyle="hachure"` only for a shape with no text inside.
- A box has one label in its centre. A second line inside the same box goes at least 1.6 × `fontSize` below the first (Thai marks need that room), and the first line moves up to make room: never put a second label on the box's centre. The check page reports labels of one drawing that sit on top of each other as a `text-overlap` problem.
- Words in a drawing are labels: keep each next to the thing it names (a note about an arrow goes on the arrow, a note about a box goes in or beside that box), and put any sentence in the slide's text. A drawing says one thing: when it needs a second picture, make a second slide.
- Give the drawing the props the slides need (`highlight`, `current`), so one drawing serves several slides: the same picture for the same concept, with the part under discussion highlighted, is what keeps a learner oriented. The topic's picture grows (`plan-list.md`): give it a `step` (or `mode`) prop whose values add one element each, draw every element of every step in the same place on every slide, and show the later elements only from their step on, so the picture never jumps between slides.
- A drawing of data (points, bars, a line, numbers) takes its positions from the numbers the code uses and prints: put the same values in the drawing's code and compute each position from them with one scale function, never by eye, so the picture and the real output agree.
- **A prediction shows the picture with the answer covered.** When a `Question` asks about something the topic's picture shows, give the drawing a `hide` prop that draws a `?` in place of that one element, and pass it as the `visual`: `<Graph step={2} hide="result" />` on the `Question`, the same drawing without `hide` on the `Answer`. The learner then sees the one thing appear. A `Question` with no picture is mostly an empty slide.
- Spaces in a `<text>` are drawn as written, so terminal output in a drawing keeps its indent and columns (`fontFamily="var(--rs-mono)"` lines them up).
- A commit hash, an id or a number in a drawing is the one in the Part's output. When you run an example again, change the drawing too.
- The same concept has the same colour all through the Part (and the course: see `course-notes.md`).
- Draw nothing you have not looked at: you will take a screenshot of every distinct drawing in the check step.
- No faces, hands, realistic objects or logos: a sketch gets them wrong. Use a labelled shape instead.

## Code

A topic with code shows the real program and its real output.

**A Part of a course with a playground** (`<course_dir>/playground` exists): the code is the playground's, never typed here, so a slide cannot drift from the repo.
1. Declare each listing in `<web>/src/parts/part-NN.sources.json` by its branch and path in the playground: `{"answer": {"branch": "solutions", "path": "lessons/03-click/Click.test.tsx", "lang": "tsx", "output": "runs/03-solutions.txt"}}`. `output` is optional: the chapter's real run on that branch, which course-builder saves under `<course_dir>/runs/`. A whole run rarely fits a slide, and never a Compare half: add `"outputLines": "last:3"` (its last 3 lines), `"5"`, `"5-8"`, `"5-"` (lines counted from 1), or ranges joined with commas: an excerpt of a table keeps its header, `"1-2,15-18"`; or `"has:<text>"`, every line holding that text, when the tool prints its results in a different order on each run (Vitest prints test files as they finish) to show an excerpt of the real file. Any of these join with commas, `"has:FAIL: TestA,has:FAIL: TestB"` or `"1,has:ok"`; a comma inside a `has:` text stays in the text unless `has:`, `last:` or a number follows it. A line number points at whatever line is there after the next run: a header the run prints or a new test above it moves the excerpt by a line, and nothing reports it. So pick a line that can move by its text with `has:`, and look at each excerpt on its slide after a sync. Never override an output in the data file with a typed or trimmed copy; to show two parts of one run, declare two listings with the same `output` and different `outputLines`.
2. Run `python3 <skill>/scripts/sync_listings.py <course_dir> --part <N>`. It writes `part-NN.playground.ts` from the playground; never edit that file.
3. In `part-NN.data.ts`, import `playgroundListings` and `playgroundOutputs` from `./part-NN.playground` and spread them first: `export const listings: Record<string, Listing> = { ...playgroundListings };`, and the same for `outputs`. A listing that is not in the playground (a one-line illustration) goes after the spread, as below.
4. Show the lines a slide needs with `lines`: a whole exercise file is longer than a slide.

Otherwise:
1. Write the program in `part-NN.data.ts`: `listings.<name> = { lang: 'python', status: 'verified', reason: '', code: '…' }`.
2. **Run it** with the real interpreter (Bash). Put exactly what it printed in a terminal (`research.md`, How to research) in `outputs.<name> = { lang: 'text', info: 'text', text: '…' }`.
3. When you cannot run it, set `status: 'unverified'`, give a `reason`, mark the output `info: 'text illustrative'` and put a `notice` on the slide that says so to the learner: what they may see that differs, or what to check ("your version may print another number here"). Never write it about yourself or the making of the slides ("not tested while making the slides"): that goes in `research.md` and in your reply. Tell the user.
4. `<Example snippet="name" highlight={[[2, 3]]} …/>` shows the lines; `lines` picks an excerpt (whole listing by default). An `Example`'s excerpt keeps the lines that print what its output shows, joined to the rest with `⋯` (`lines={[[4, 5], [8, 9]]}`): output under code that prints nothing reads as numbers from nowhere, and the check page notes it as `hidden-output`. The one copy button copies exactly what the slide shows.
5. **Room on an `Example` slide:** as a starting point, with a body of two or three lines it holds about 11 rows of code and output together at 1280 × 720 (a notice takes two of them), and each `⋯` marker between two ranges of `lines` takes a row. A line longer than about 100 characters does not fit across at 1280 (about 37 on a phone). The check page measures each box and is the judge: `clipped-code` names the rows cut off at the bottom (and a highlighted line among them), `wide-line` the line wider than the box. Show fewer lines with `lines`, shorten the output, drop the body, or break a long line in the program. When one short command prints more than that (a real `git status`), use `Output` with `command`: it holds about 15 rows under a one-line body, and the learner still has the command to copy.
6. **Highlight only the one place the learner must look at** (a line or two). When most of the lines matter, highlight none: a highlight on everything points at nothing. The check page reports a highlight on more than half of the shown lines.

## Writing the text

- Write in the learner's language, in short sentences, as you would explain it to the person across the table. No source voice ("X states that…"), no names of institutions or papers, no term the learner has not met.
- One new idea per slide, explained in full sentences: at most 320 characters of text in Thai (440 elsewhere). When it will not fit, make two slides: do not shrink the text.
- Name things as the code does, and use no analogy in place of them.
- A title says what the slide is about in the learner's words ("Why a list has a first position 0"), not a label ("Indexing").
- The `parts` slide of a component says what it is, what it does here, and shows it in the picture or the code line.
- Facts come from `research.md`. When you need one that is not there, research it first and add it.
