# Putting it into a project

For a project with `@playwright/test` 1.56 or later, Node 20.11 or later, and git.

1. **Read** the Playwright configuration, the tests and the folders of the app. When there are no tests yet, make the folder first.
2. **Propose the areas and wait for the answer.** Name them after what a person does (`@cart`, `@login`), not after technical layers. Few are better: an area is worth having when its tests can run without the others. Show for each area the code that belongs to it and how many tests it would have. Name the flows that get `@main`: three to five, the ones the owner would try by hand after a release.
3. **Run** `python3 <skill>/scripts/setup.py <project>`, with `--tests <folder>` when the tests are not in `e2e`. Run it again at any time to bring the script and the block up to date.
4. **Fill in `areas.json`.** `*` stands for part of one name, `**` for any folders, and every other sign for itself, also the brackets in `app/(shop)/[id]/`. A pattern may start with `../` for another package of the same repository. A sign-in setup and data files of the tests need a line too: Playwright does not know which tests use them. An area wins over `ignore`.
5. **Tag the tests,** at `test.describe` where a whole file belongs to one area: `test("…", { tag: ["@cart", "@main"] }, …)`. Change nothing else in them. An old test gets its new form when its part is changed.
6. **Check:** run `e2e:changed` with all areas and `-- --list`. It has to name as many tests as `playwright test --list`, the setup projects aside. Then change one file of an area without committing, run `e2e:changed -- --list`, see the right tests, and undo the change. With npm, write `-- -- --list`.

`setup.py` reports as JSON:

| Field | Meaning |
|---|---|
| `created`, `updated`, `unchanged` | files |
| `kept` | scripts in `package.json` that were there under the same name and stay as they are. Look at them: `e2e` has to run all tests. When the tests need a build first, put it into `e2e:changed` as well |
| `hidden_from_claude` | `null`, or the file `by` which Claude Code does not read `AGENTS.md`. Offer the user to `add` the line in the file `to` |

Leave git hooks and CI to the user. When they ask: lint and types in `pre-commit`, the whole suite in `pre-push` or CI. Choosing by area can miss an effect on another part, so the whole suite has to run somewhere before a merge.
