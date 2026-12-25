// One slide per mistake the check page must report, then slides it must leave alone. Laid out in a real browser by tests/test_check_in_browser.py.
import { Answer, Bars, C, Cells, Cover, Cycle, Deck, Example, Explain, Flow, Nested, Network, Output, Pipeline, Question, SketchArrow, SketchRect } from '../components';
import { listings, meta, outputs } from './part-01.data';

const INK = '#2b2b2b';
const S = 'Opening';

const ArrowThroughLabel = () => (
  <svg className="rs-figure" viewBox="0 0 460 200">
    <SketchArrow seedKey="through" x1={20} y1={100} x2={440} y2={100} stroke={INK} />
    <text x={230} y={100} textAnchor="middle" dominantBaseline="central" fontSize={22}>struck label</text>
  </svg>
);
const LabelOverItsBox = () => (
  <svg className="rs-figure" viewBox="0 0 460 200">
    <SketchRect seedKey="narrow" x={180} y={70} w={100} h={60} stroke={INK} />
    <text x={230} y={100} textAnchor="middle" dominantBaseline="central" fontSize={22}>wider than its box</text>
  </svg>
);
const Labels = ({ lines }: { lines: string[] }) => (
  <svg className="rs-figure" viewBox="0 0 460 200">
    {lines.map((line, i) => <text key={line} x={20} y={50 + i * 50} fontSize={20}>{line}</text>)}
  </svg>
);
/** A label on an arrow (above it), and a label that fills its box: both are drawn right. */
const Clean = () => (
  <svg className="rs-figure" viewBox="0 0 460 200">
    <SketchRect seedKey="fits" x={20} y={70} w={140} h={60} rounded stroke={INK} />
    <text x={90} y={100} textAnchor="middle" dominantBaseline="central" fontSize={22}>a full box</text>
    <SketchArrow seedKey="beside" x1={170} y1={100} x2={440} y2={100} stroke={INK} />
    <text x={300} y={78} textAnchor="middle" dominantBaseline="central" fontSize={20}>sends</text>
  </svg>
);

export default function Part01() {
  return (
    <Deck meta={meta} diagrams={{}} listings={listings} outputs={outputs}>
      <Cover id="1-001" section={S} title={<>Broken on purpose</>} />
      <Example id="1-002" section={S} title={<>An output cut at the bottom</>} body={<>The run is longer than the room.</>} snippet="long" />
      <Explain id="1-003" section={S} title={<>An arrow through a label</>} body={<>b</>} visual={<ArrowThroughLabel />} />
      <Explain id="1-004" section={S} title={<>A label over its own box</>} body={<>b</>} visual={<LabelOverItsBox />} />
      <Question id="1-005" section={S} question={<>Which one?</>} body={<>Pick one.</>} items={[<>first</>, <>second</>]} />
      <Answer id="1-006" section={S} answer={<>It is choice 2</>} why={<>b</>} revisit="1-005" />
      <Example id="1-007" section={S} title={<>No output of that name</>} body={<>b</>} snippet="noOutput" />
      <Example id="1-008" section={S} title={<>Lines past the end</>} body={<>b</>} snippet="oneLine" lines={[[1, 6]]} />
      <Explain id="1-009" section={S} title={<>A hash from an earlier run</>} body={<>b</>} visual={<Labels lines={['9d8e7f6']} />} />
      <Example id="1-010" section={S} title={<>The real hash</>} body={<>b</>} snippet="commit" />
      <Explain id="1-011" section={S} title={<>The same hash, and an indent</>} body={<>Run <C>git --version</C> once</>} visual={<Labels lines={['4f2a9c1', '    indented']} />} />
      <Explain id="1-012" section={S} title={<>Labels that sit well</>} body={<>b</>} visual={<Clean />} />
      <Explain id="1-013" section={S} title={<>Flow and cells</>} body={<>b</>} visual={<><Flow steps={['read', 'sort', 'print']} highlight={1} /><Cells cells={['mia', 'al', 'zed']} highlight={1} /></>} />
      <Explain id="1-014" section={S} title={<>Pipeline and nested</>} body={<>b</>} visual={<><Pipeline stages={[{ label: 'read', note: 'a file' }, { label: 'sort', note: 'by name' }]} highlight={1} /><Nested levels={['all', 'some', 'one']} highlight={1} /></>} />
      <Explain id="1-015" section={S} title={<>Bars, network, cycle</>} body={<>b</>} visual={<><Bars bars={[{ label: 'a', value: 3 }, { label: 'b', value: 5 }]} /><Network layers={[2, 3, 1]} highlight={1} /><Cycle steps={['read', 'think', 'write']} highlight={1} /></>} />
      <Output id="1-016" section={S} title={<>A long run with its command</>} body={<>b</>} snippet="status" command="git status" />
    </Deck>
  );
}
