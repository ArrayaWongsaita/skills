# Acceptance checks

What `readable-code` must do, and where each check is tested. The tests need Node and `typescript`: no network, no model.

```bash
pnpm --dir skills/coding/readable-code/tests/project install --frozen-lockfile
uv run --no-project --python 3.12 --with pytest pytest skills/coding/readable-code/tests -q
```

| # | Check | Tested in |
|---|---|---|
| 1 | The example does what the request above it says, and `side-by-side.mjs` prints for it what the text shows | `test_skill_md.py` |
| 2 | `readable.mjs` asks about what makes code long or hard, and stays silent about good code, such as the example | `test_readable.py`, `test_skill_md.py` |
| 3 | It looks at the lines that changed, under any file name, and leaves out tests and the core of an architecture project | `test_readable.py` |
| 4 | `side-by-side.mjs` finds each line, makes each call and prints what it gave, with the values and helpers that the calls use. It asks about code that stands nowhere, and about a function of the request that gives nothing back. It names the lines with a decision that no sentence names, and asks nothing about them | `test_side_by_side.py` |
| 5 | Every call stands below its sentence, with all that it gave: each thing of a long list has a line of its own, a response shows the headers that the code has set, and calls that follow each other and gave the same share their outcome. No line that could go on below is wider than 120 signs | `test_calls_in_the_block.py`, `test_side_by_side.py` |
| 6 | It asks about a limit that no call stands at, an order, a filter or a rounding that changed nothing, and a place that no call gets to. The calls give the same while they are watched | `test_what_the_calls_show.py`, `test_lines_that_no_call_reaches.py` |
| 7 | `--pull-request` prints a list with a box for each sentence, and nothing else on stdout: no question, no path of the computer | `test_for_a_pull_request.py` |
| 8 | In `sentences.tsx` each call gets an empty page, from jsdom or happy-dom, and the block shows what a person reads there: texts, buttons, fields with their value, what is disabled or ticked. Nothing that is hidden. A project that cannot make a page gets told so | `test_on_a_page.py` |
| 9 | Code is imported as its bundler does it: aliases, JSX, enums, styles and pictures, JSON, `server-only`, and packages such as `next/image` | `test_imports.py`, `test_side_by_side.py`, `test_on_a_page.py` |
| 10 | The example in `references/architecture.md` passes the checks of the `arch-*` template | `skills/architecture/tests/test_template_checks.py` |

## Trials

The numbers are under "Results" in the [design](../../../../docs/superpowers/specs/2027-01-01-readable-code-design.md): nineteen tasks with DeepSeek V4.1 Flash, three with Claude Opus, against the same tasks without anything and with one sentence about style.

The last four versions, which differ in the text about open questions and in the page for components, wrote 33 programs in rounds 27 to 30: all 33 passed their hidden tests. 24 of the 26 replies held the block exactly as it was printed, and the script wrote all seven descriptions of pull requests. After the last run the script got small changes that no worker has used yet: how a select, a link around a whole card, a broken-up tag and the spaces of a text are shown, and how packages are imported. Their tests were written first, and the script was run on some 150 kept programs again.

What went wrong in earlier versions, and is worth a look after each change:

| Fault | When |
|---|---|
| The reply has no block, or tells it again in other words | half of the runs, while the file was called `proof.ts` |
| The block in the reply is not what the script printed | 6 of 24 replies: four left out the last line, one typed `24 * 60 * 1000` for `24 * 60 * 60 * 1000`, one wrote steps out that the block shortens to `…`. 10 of 97 since the text says that the last line stays. One of them completed a list from memory that the script had cut: nothing is cut there any more. The last two: one put `await` back into a line, one shortened a step of 1,000 signs to `{ … }` |
| A function gives nothing back where the request says "gives the price" | 8 of 34 large programs, before the script made the calls. Five tables that the writer filled in by hand even said that the price was there |
| `return book(…)` without `await` in a `try`, so its `catch` sees no failure | 2 of 14 runs, before `readable.mjs` asked about it |
| The writer opens the scripts and writes code for their questions | 15 of 19 runs, before the text said to run them without opening them; 4 of the last 33 |
| Good code is changed to get rid of a question | 3 of the 32 times that the script asked which sentence wants a decision. It only tells the reader now |
| The block is green although the code is wrong | 3 of the last 140 programs. Twice a name was free again, but its visitors got the old link, and no call sent one there. Once a table was sorted the wrong way round, and nothing in the data of its calls depended on it: the script watches the code since then, and asks about such an order. All four reviews of the first of them found the fault, two with the skill and two without, so a review by somebody else is the better net |
| A call stands below a sentence and shows nothing of it | 1 of 100 sentences: "the first 10 m³ cost 8 baht each" with calls that gave how much was used, and not the price. The script does not see it |

## A trial of your own

Give a fresh agent a request of 10 to 15 sentences, once with the skill and once without, and write the tests yourself before. Then look at

- the tests: the skill must not cost a single one
- the block at the end of the reply: is it there, and copied as it was printed? Does each line do what its sentence says? Can you check each outcome with nothing else at hand?
- the lines that a reviewer reads for each sentence, and those that belong to no sentence
- `node scripts/readable.mjs <files>` on both results: about 5 places in 100 lines without the skill, almost none with it

A strong model as a reviewer finds planted faults in every style, and a small one in none, so neither shows a difference.

## Results for architecture projects

`references/architecture.md` was the whole skill until 2027-01-01. For contract 2.0, 24 whole programs were built from nothing with it and the `arch-*` skills: see the [contract 2.0 design](../../../../docs/superpowers/specs/2026-12-26-architecture-contract-2-design.md). Its first trials (contract 1.0, 2026-12-25, two runs for each task) showed what it is for. Without it, all four results passed `pnpm check`, and still

| Problem | Runs |
|---|---|
| money, durations or moments without a unit: `amount: number`, `now: number` | 4 of 4 |
| a business comparison without a name, in a function of about 35 lines | 3 of 4 |
| two words for a rejection in one module | 2 of 4 |
| `isWithinNoticeLimit` for a notice that is too short | 1 of 4 |

With it, none of them was left. To try it again, make a project with `arch-core/scripts/scaffold.py` and ask for one of these modules, with its domain, use case, ports, an adapter in memory, public API and tests:

1. Refund of an order: allowed when the order is paid, is not refunded yet, was paid at most 30 days ago, and the amount is not above the amount paid. The order is saved with the refund; the caller gets the refunded amount and what is left of the payment.
2. Cancelling a booking: allowed when it belongs to the guest who asks, is confirmed, is not cancelled yet, and starts at least 24 hours from now. At least 7 days before the start the guest gets the whole price back, later half of it, rounded down to a whole cent.

Each refusal has its own reason, an unknown id too, and a refusal about a limit carries its numbers. `pnpm check` must exit 0. Then read `domain/` and `application/` for what no checker sees: a comparison without a name, a name that says the reverse, an amount without its unit, two words for one thing.
