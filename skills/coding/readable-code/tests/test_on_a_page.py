"""A component is tried on a page, and the block shows what a person reads there."""
import subprocess
import textwrap

import pytest

from conftest import MODULES, SKILL

GUEST_LIST = """
import { useState } from "react";

export type Guest = { name: string; isComing: boolean };

export function GuestList({ guests, onInvite }: { guests: Guest[]; onInvite: (name: string) => void }) {
  const [search, setSearch] = useState("");
  const found = guests.filter((guest) => guest.name.toLowerCase().includes(search.toLowerCase()));

  return (
    <section>
      <h2>Guests</h2>
      <label>Search <input value={search} onChange={(event) => setSearch(event.target.value)} /></label>
      {found.length === 0 ? <p role="alert">Nobody has this name.</p> : <p>{found.length} of {guests.length}</p>}
      <ul>
        {found.map((guest) => (
          <li key={guest.name}>
            <span>{guest.name}</span>
            {guest.isComing && <b>is coming</b>}
            <button disabled={guest.isComing} onClick={() => onInvite(guest.name)}>Invite</button>
          </li>
        ))}
      </ul>
    </section>
  );
}
"""

AROUND = """
import { fireEvent, render, screen } from "@testing-library/react";
import { GuestList } from "./guest-list.tsx";

const guests = [{ name: "Ann", isComing: true }, { name: "Ben", isComing: false }, { name: "Cy", isComing: false }];
const invited: string[] = [];
const open = (all = guests) => render(<GuestList guests={all} onInvite={(name) => invited.push(name)} />);
const search = (name: string) => { const page = open(); fireEvent.change(page.getByLabelText("Search"), { target: { value: name } }); return page; };
"""


@pytest.fixture(params=["jsdom", "happy-dom"])
def with_page(project, request):
    return with_packages(project, request.param)


def with_packages(project, *makers):
    (project / "node_modules/@testing-library").mkdir()
    for name in ["react", "react-dom", "@testing-library/react", *makers]:
        if not (MODULES / name).exists():
            pytest.skip("pnpm --dir skills/coding/readable-code/tests/project install --frozen-lockfile")
        (project / "node_modules" / name).symlink_to(MODULES / name)
    return project


def rows_of(rows):
    return f"{AROUND}\nexport default [\n{textwrap.dedent(rows)}\n];\n"


def block_of(project, rows, code=GUEST_LIST, name="guest-list.tsx"):
    done = side_by_side(project, rows, code, name)
    assert done.returncode == 0, done.stderr
    return done.stdout


def side_by_side(project, rows, code=GUEST_LIST, name="guest-list.tsx"):
    (project / name).write_text(code)
    (project / "sentences.tsx").write_text(rows)
    return subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.tsx", name], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)


def test_a_component_shows_what_a_person_reads(with_page):
    shown = block_of(with_page, rows_of('["The page names all guests.", "found.map", () => open(guests)],'))
    assert """
      open(guests) →
        | ## Guests
        | Search ""
        | 3 of 3
        | - Ann is coming [Invite] (disabled)
        | - Ben [Invite]
        | - Cy [Invite]
""" in shown


def test_somebody_uses_it(with_page):
    shown = block_of(with_page, rows_of('''
      ["A search finds a part of a name.", "includes(search", () => search("be")],
      ["Without such a guest it says so.", "Nobody has this name.", () => search("zoe").getByRole("alert")],
      ["`onInvite` gets the name.", "onInvite(guest.name)", () => { fireEvent.click(open().getAllByText("Invite")[1]); return invited; }],
    '''))
    assert 'search("be") → ## Guests ↵ Search "be" ↵ 1 of 3 ↵ - Ben [Invite]' in shown
    assert 'search("zoe").getByRole("alert") → alert: Nobody has this name.' in shown
    assert "fireEvent.click(open().getAllByText(\"Invite\")[1]); invited → [ 'Ben' ]" in shown


def test_a_list_of_parts(with_page):
    shown = block_of(with_page, rows_of('''
      ["Guests stand in a list.", "<li", () => open().getAllByRole("listitem")],
      ["Without such a guest there are none.", "found.length === 0", () => search("zoe").queryAllByRole("listitem"), () => search("zoe").queryByText("Ann")],
    '''))
    assert """      open().getAllByRole("listitem") → - Ann is coming [Invite] (disabled) ↵ - Ben [Invite] ↵ - Cy [Invite]\n""" in shown
    assert """      search("zoe").queryAllByRole("listitem") → [] · search("zoe").queryByText("Ann") → null\n""" in shown


PARTS = """
export function Parts() {
  return (
    <form>
      <a href="/home">Home</a>
      <label><input type="checkbox" defaultChecked /> News</label>
      <label><input type="radio" name="size" /> Small</label>
      <label><input type="radio" name="size" defaultChecked /> Large</label>
      <input aria-label="Your name" placeholder="Ann Lee" />
      <textarea aria-label="Note" defaultValue="Two lines" />
      <label>Level <select defaultValue="b"><option value="a">All levels</option><option value="b">Beginner</option></select></label>
      <button type="button" aria-expanded="true">Menu</button>
      <button type="button" role="switch" aria-checked="true" aria-label="Dark" />
      <p hidden>Not seen</p>
      <p style={{ display: "none" }}>Not seen</p>
      <input type="hidden" value="Not seen" />
      <details><summary>More</summary><p>Not seen</p></details>
      <details open><summary>Prices</summary><p>Free</p></details>
      <input aria-label="E-mail" type="email" defaultValue="ann" required aria-invalid="true" />
      <img src="ann.png" alt="Ann" />
      <svg aria-hidden="true"><title>Not seen</title></svg>
      <ol><li>One<ul><li>Inside</li></ul></li><li>Two</li></ol>
      <ul><li><h3>Yoga</h3><p>50 baht</p><div><button type="button">Book</button></div></li></ul>
      <table><thead><tr><th>Name</th><th>Seats</th></tr></thead><tbody><tr><td>Ann</td><td><p>2</p><p>of 3</p></td></tr></tbody></table>
    </form>
  );
}
"""


def test_each_part_of_a_page(with_page):
    rows = 'import { render } from "@testing-library/react";\nimport { Parts } from "./parts.tsx";\nexport default [["All of it.", "<form>", () => render(<Parts />)]];'
    assert """
        | [Home](/home)
        | [x] News
        | ( ) Small
        | (x) Large
        | Your name "" placeholder "Ann Lee"
        | Note "Two lines"
        | Level "Beginner" of All levels, Beginner
        | [Menu] (open)
        | [x] Dark
        | More
        | Prices
        | Free
        | E-mail "ann" (required, invalid)
        | (picture: Ann)
        | 1. One
        |   - Inside
        | 2. Two
        | - Yoga · 50 baht · [Book]
        | Name | Seats
        | Ann | 2 of 3
""" in block_of(with_page, rows, PARTS, "parts.tsx")


def test_things_of_a_list_or_a_table_stand_in_one_line(with_page):
    rows = """
import { render } from "@testing-library/react";
import { Parts } from "./parts.tsx";
const page = () => render(<Parts />);
export default [["Lists.", "<li", () => page().getAllByRole("list")[2]], ["Tables.", "<tr", () => page().getByRole("table"), () => page().container.querySelectorAll("td")], ["Level.", "<select", () => page().getByLabelText("Level")]];
"""
    shown = block_of(with_page, rows, PARTS, "parts.tsx")
    assert 'page().getAllByRole("list")[2] → - Yoga · 50 baht · [Book]\n' in shown
    assert 'page().getByRole("table") → Name | Seats ↵ Ann | 2 of 3\n' in shown
    assert 'page().container.querySelectorAll("td") → Ann ↵ 2 ↵ of 3\n' in shown
    assert 'page().getByLabelText("Level") → Level "Beginner" of All levels, Beginner\n' in shown


def test_a_long_thing_of_a_list_has_a_line_for_each_part(with_page):
    code = "export function Long() {\n  return <ul><li><p>A first part that alone fills half of a line in the block.</p><p>A second part that alone fills half of a line in the block.</p></li></ul>;\n}\n"
    rows = 'import { render } from "@testing-library/react";\nimport { Long } from "./long.tsx";\nexport default [["Long.", "<li", () => render(<Long />)]];'
    assert """
        | - A first part that alone fills half of a line in the block.
        |   A second part that alone fills half of a line in the block.
""" in block_of(with_page, rows, code, "long.tsx")


def test_a_component_that_shows_nothing(with_page):
    rows = 'import { render } from "@testing-library/react";\nimport { Nothing } from "./nothing.tsx";\nexport default [["It shows nothing.", "return null", () => render(<Nothing />)]];'
    assert "render(<Nothing />) → nothing\n" in block_of(with_page, rows, "export function Nothing() {\n  return null;\n}\n", "nothing.tsx")


def test_a_part_that_no_call_has_used_is_asked_about(with_page):
    shown = block_of(with_page, rows_of('["The page names all guests.", "found.map", () => open()],'))
    assert "- No call gets to `setSearch(event.target.value)` (:13)." in shown
    assert "- No call gets to `onInvite(guest.name)` (:20)." in shown


def test_styles_and_pictures_that_a_component_imports(with_page):
    (with_page / "card.css").write_text(".card { color: red; }")
    (with_page / "card.module.css").write_text(".title { color: red; }")
    (with_page / "ann.png").write_bytes(b"\x89PNG")
    code = """
import "./card.css";
import picture from "./ann.png";
import styles from "./card.module.css";

export function Card() {
  return <p className={styles.title}><img src={picture} alt="Ann" /> Ann</p>;
}
"""
    rows = 'import { render } from "@testing-library/react";\nimport { Card } from "./card.tsx";\nexport default [["A card has a picture.", "<img", () => render(<Card />)]];'
    assert "render(<Card />) → (picture: Ann) Ann\n" in block_of(with_page, rows, code, "card.tsx")


def test_a_project_that_cannot_make_a_page(project):
    done = side_by_side(with_packages(project), rows_of('["The page names all guests.", "found.map", () => open()],'))
    assert (done.returncode, done.stdout) == (2, "")
    assert "needs jsdom or happy-dom" in done.stderr and "by hand" in done.stderr


def test_other_code_gets_no_page(project):
    with_packages(project, "jsdom")
    (project / "code.ts").write_text("export const hasPage = () => typeof document;\n")
    (project / "sentences.ts").write_text('import { hasPage } from "./code.ts";\nexport default [["On a server there is no page.", "typeof document", () => hasPage()]];\n')
    done = subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.ts", "code.ts"], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert "hasPage() → undefined\n" in done.stdout


def test_each_call_gets_an_empty_page(with_page):
    shown = block_of(with_page, rows_of('''
      ["The page names all guests.", "found.map", () => { open(); return screen.getAllByRole("listitem").length; }, () => { open(); return screen.getAllByRole("listitem").length; }],
    '''))
    assert "screen.getAllByRole(\"listitem\").length → 3" in shown
    assert "→ 6" not in shown


def test_a_project_without_testing_library(with_page):
    """React alone can draw too. Nobody takes away what it has drawn, and still the next call gets an empty page."""
    (with_page / "node_modules/@testing-library/react").unlink()
    rows = """
import { act } from "react";
import { createRoot } from "react-dom/client";
import { GuestList } from "./guest-list.tsx";

const guests = [{ name: "Ann", isComing: true }, { name: "Ben", isComing: false }];
const open = async () => {
  const place = document.body.appendChild(document.createElement("main"));
  await act(async () => createRoot(place).render(<GuestList guests={guests} onInvite={() => {}} />));
  return place;
};
export default [
  ["The page names all guests.", "found.map", async () => (await open()).querySelectorAll("li"), async () => { await open(); return document.querySelectorAll("li").length; }],
];
"""
    shown = block_of(with_page, rows)
    assert 'open().querySelectorAll("li") → - Ann is coming [Invite] (disabled) ↵ - Ben [Invite]\n' in shown
    assert 'document.querySelectorAll("li").length → 2\n' in shown


def test_a_part_of_the_page_inside_of_something_else(with_page):
    shown = block_of(with_page, rows_of('''
      ["Ben can be invited.", "onInvite(guest.name)", () => ({ button: open().getAllByText("Invite")[1], guests: 3 }), () => new Map([["Ben", open().getAllByRole("listitem")[1]]])],
    '''))
    assert "→ { button: [Invite], guests: 3 }" in shown
    assert "→ Map(1) { 'Ben' => - Ben [Invite] }" in shown


def test_a_page_that_changes_later_is_shown_as_it_was(with_page):
    shown = block_of(with_page, rows_of('''
      ["A search finds a part of a name.", "includes(search", () => { const page = open(); const before = page.getAllByRole("listitem").length; fireEvent.change(page.getByLabelText("Search"), { target: { value: "cy" } }); return [before, page.getByRole("list")]; }],
    '''))
    assert 'before → 3\n      page.getByRole("list") → - Cy [Invite]\n' in shown


def test_a_part_that_is_not_on_the_page(with_page):
    shown = block_of(with_page, rows_of('["Ann is a guest.", "found.map", () => open().getByText("Anna")],'))
    assert 'open().getByText("Anna") → throws Unable to find an element with the text: Anna.\n' in shown
    assert "<body>" not in shown
    assert '"Ann is a guest.": `open().getByText("Anna")` breaks: Unable to find an element with the text: Anna.\n' in shown


def test_a_component_without_the_name_that_gives_it_a_page(project):
    with_packages(project, "jsdom")
    (project / "guest-list.tsx").write_text(GUEST_LIST)
    for call in ["open()", "render(createElement(GuestList, { guests, onInvite: String }))"]:
        around = AROUND if call == "open()" else 'import { createElement } from "react";\nimport { render } from "@testing-library/react";\nimport { GuestList } from "./guest-list.tsx";\nconst guests = [];\n'
        (project / "sentences.ts").write_text(f'{around}\nexport default [["The page names all guests.", "found.map", () => {call}]];\n')
        done = subprocess.run(["node", str(SKILL / "scripts/side-by-side.mjs"), "sentences.ts", "guest-list.tsx"], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        assert (done.returncode, done.stdout) == (2, "")
        assert "gets a page when this file is called sentences.tsx" in done.stderr


ASK = """
export function Ask({ name, isSending, onNo }: { name: string; isSending: boolean; onNo: () => void }) {
  return (
    <section>
      <h2
        className="text-2xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-100 sm:text-3xl lg:text-4xl"
      >
        Invite {name}?
      </h2>
      <button
        type="submit"
        disabled={
          isSending
        }
        className="rounded bg-blue-600 px-4 py-2 text-white disabled:opacity-50"
      >
        Yes
      </button>
      <button type="button" onClick={() => onNo()}>
        Not now
      </button>
      <small>It costs nothing.</small>
      <p>
        Hello <b>{name}</b>, you have {name.length} new letters
      </p>
      <input
        aria-label="Note"
        defaultValue={name}
      />
    </section>
  );
}
"""


def test_what_a_formatter_has_broken_up_stands_with_its_tag(with_page):
    """`:20  Not now` says nothing about the button, and `disabled={isSending}` not what is disabled."""
    rows = """
import { render } from "@testing-library/react";
import { Ask } from "./ask.tsx";
const ask = (isSending: boolean) => render(<Ask name="Ann" isSending={isSending} onNo={() => {}} />).getAllByRole("button");
export default [
  ["It asks first.", "Invite {name}?"],
  ["While it is sent, the button is disabled.", ["isSending\\n", "Yes"], () => ask(true)[0]],
  ["`Not now` sends nothing.", "Not now", () => ask(false)[1]],
  ["It costs nothing.", "It costs nothing."],
  ["It says how many letters there are.", "you have {name.length}"],
  ["A note begins with the name.", "defaultValue={name}"],
];
"""
    shown = block_of(with_page, rows, ASK, "ask.tsx")
    assert "\n  :5  <h2 …>Invite {name}?</h2>\n" in shown
    assert "\n  :12  <button … disabled={isSending} …>\n  :10  <button …>Yes</button>\n" in shown
    assert """\n  :19  <button type="button" onClick={() => onNo()}>Not now</button>\n""" in shown
    assert "\n  :22  <small>It costs nothing.</small>\n" in shown
    assert "\n  :23  <p>Hello <b>{name}</b>, you have {name.length} new letters</p>\n" in shown
    assert "\n  :28  <input … defaultValue={name} />\n" in shown
    assert '"`Not now` sends nothing.": no call gets to `onNo()`.' in shown


CARDS = """
export function Cards() {
  return (
    <main>
      <a href="/plants/fern"><h3>Fern</h3><div><span>50</span><span>baht</span></div><p>Loves shade</p></a>
      <a href="/plants/a-long-one"><h3>A plant with a name that fills half of a line in the block</h3><p>A text about it that fills the other half of this line</p></a>
      <button type="button"><svg aria-hidden="true" /><span>Add</span><kbd>A</kbd></button>
      <label htmlFor="price">Price<small>in baht</small></label><input id="price" defaultValue="50" />
      <span id="to">Water</span><span id="what">on</span><input aria-labelledby="to what" defaultValue="Monday" />
    </main>
  );
}
"""


def test_parts_of_a_name_do_not_run_into_each_other(with_page):
    """A card that is a link as a whole read `[FernLoves shade50baht](/plants/fern)`."""
    rows = 'import { render } from "@testing-library/react";\nimport { Cards } from "./cards.tsx";\nexport default [["All of it.", "<main>", () => render(<Cards />)]];'
    assert """
        | [Fern · 50 baht · Loves shade](/plants/fern)
        | [### A plant with a name that fills half of a line in the block
        |   A text about it that fills the other half of this line](/plants/a-long-one)
        | [Add A]
        | Price in baht "50"
        | Water on
        | Water on "Monday"
""" in block_of(with_page, rows, CARDS, "cards.tsx")


LETTER = """
export function Letter() {
  return (
    <article>
      <p>Hello <b>Ann</b>, you owe <i>50</i><i>baht</i> (<a href="/why">why?</a>). It is <b>Ben</b>'s turn , too.</p>
      <p><span>Seats:</span><span>3</span><span>, two of them free</span></p>
    </article>
  );
}
"""


def test_a_text_keeps_its_own_spaces(with_page):
    """Parts beside each other stand apart, as `50 baht`, but `Ann ,` would be a fault that the page does not have. One that it has stays."""
    rows = 'import { render } from "@testing-library/react";\nimport { Letter } from "./letter.tsx";\nexport default [["All of it.", "<article>", () => render(<Letter />)]];'
    shown = block_of(with_page, rows, LETTER, "letter.tsx")
    assert "| Hello Ann, you owe 50 baht ([why?](/why)). It is Ben's turn , too.\n        | Seats: 3, two of them free\n" in shown or "→ Hello Ann, you owe 50 baht ([why?](/why)). It is Ben's turn , too. ↵ Seats: 3, two of them free\n" in shown, shown
