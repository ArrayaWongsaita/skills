# Design: playwright-e2e

Status: approved by the owner on 2026-12-27.

## Intent and why

Agents write end-to-end tests, but often not for what matters, so faults still get through. The suite grows anyway, and an agent runs all of it, several times in one task. In a project that has become large, every change then takes long.

This skill makes an agent choose the right cases first, write them so that a reviewer understands them at once, and run only the tests of the part it changed.

## Goals

1. Every new test guards against a named fault that no other test catches, and is seen to fail when that fault is there.
2. No more tests than that needs.
3. A reviewer reads a test from top to bottom without opening another file.
4. While working, an agent runs the tests of what it changed. A file that belongs to no part is reported, never skipped in silence.

## Non-goals

- A manual of the Playwright API, driving a browser, reading traces: Playwright ships skills for these (`npx playwright init-skills`).
- Unit tests. The skill only says when a case belongs there.
- Setting up a git hook or CI. The owner does this. The skill says what fits where.
- Changing `arch-nextjs`, whose `pnpm browser` builds and runs everything. That is a change of its own, after this skill works.
- Rules that a linter checks. The skill names `eslint-plugin-playwright` and does not repeat its rules.

## Anti-goals

- A long list of cases for every change, or a document of test cases to keep up to date.
- Green because no test was chosen.
- An agent that deletes tests without being told to.

## What was tried (2026-12-27)

On a small shop app with its tests, in a throwaway copy:

| Tried | Seen |
|---|---|
| A fault was planted: signing in empties the cart. All 7 tests of the flow file and the smoke file were run | all 7 passed, and lint said nothing |
| One more `expect`, on the amount at checkout | catches it; passes 5 of 5 without the fault |
| `playwright test --only-changed` after a change in a component of the app | 0 tests: it follows the imports of the tests, and tests do not import the app |
| The same after a change in a page object | the spec files that import it |
| `--list --reporter=json` | gives file, title, project and tags of every test |
| `--test-list` with tests of several files | runs exactly these, and the setup project they depend on |

## Approaches

| | Trade-off |
|---|---|
| **A. One skill with three steps: choose, write, run a part** (the owner's choice) | whoever writes a test passes the choice first; cannot be used for unit tests as it is |
| B. A skill of its own for choosing cases | serves every kind of test; an agent can load only the one for writing, and skip the step that matters most |

If the choice of cases is wanted for unit tests later, that part can move out.

For running a part:

| | Trade-off |
|---|---|
| **Tags on tests, a map from code to tags, a script that reads the git diff** (picked) | one small file to keep; sees app code; a test of a long flow can have several tags |
| `--only-changed` alone | nothing to keep; blind to app code. The script uses it for changes in the test code, where it is right |
| One folder for each part | nothing to install; a flow that crosses parts has no place, and the agent has to guess which folders to run |
| Record which code each test reaches | no map to keep; needs instrumented builds, and differs for each framework |

## The skill

`skills/testing/playwright-e2e/` (a new category):

```
SKILL.md                    the three steps, short
references/start.md         putting it into a project, new or with many tests
references/writing.md       the form of a test, with examples
template/e2e-changed.mjs    the script, Node without packages
scripts/setup.py            copies the script, adds two package scripts and the block for AGENTS.md
template/agents-block.md
tests/                      pytest
evals/acceptance.md
```

### Step 1: choose the cases

Before any test code, the agent looks at the change and at the tests of that part, and answers for each thing that could break: what does a person lose, and which test fails today?

| Answer | Then |
|---|---|
| a test fails already | nothing |
| a unit test can catch it | not an end-to-end test |
| nobody loses anything worth a test | leave it, and say so |
| no test fails, and an existing one passes this point | add an `expect` there |
| no test fails, and none passes this point | a new test |

What to look at first: money and amounts, data that is lost or shown to the wrong person, what has to survive a step to another page or a sign-in, an action that cannot be undone, a refusal. In a flow, each step checks what would be wrong if that step had failed, not only that a page came up.

The agent shows the choice as a short table (fault, caught by, what it does) and goes on. It stops only when the choice needs something it cannot know, such as whether a behaviour is meant.

Afterwards it proves each new case: plant the fault in the app, see this test fail at the expected line, take the fault out again by undoing that edit (never with `git checkout`, which can take other work with it), and see it pass. When a fault cannot be planted, the report says so.

Tests of the part that catch nothing of their own are named in the report. They are deleted only when the user agrees.

### Step 2: write

- The title says the condition and the result, not the steps.
- One behaviour for each test, with as many `expect`s as it needs. One long test for each main flow, a few in a project. It has one `test.step` for each phase; short tests have none.
- `expect` stands in the test. Helpers and page objects act and offer locators.
- A page object, handed in by a fixture, when several spec files use the page. A page used once: locators in the test.
- Values that decide the result can be seen in the test, also where a sum comes from. Helpers fill in the rest.
- No `if` and no loop in a test; several inputs become several tests from a table.
- Every test makes its own data and passes alone.
- Role, label and text first, test id after that. Web-first `expect`, never a fixed time or `networkidle`. Addresses as text, not as a regular expression.
- A comment only for a reason.

### Step 3: run the part

Every test has one or more tags. `e2e/areas.json` says which code belongs to which tag:

```json
{
  "areas": {
    "@cart": ["app/shop/cart/**", "lib/cart.ts"],
    "@checkout": ["app/shop/checkout/**"],
    "@main": ["app/layout.tsx", "lib/auth/**"]
  },
  "ignore": ["docs/**", "**/*.md"]
}
```

`@main` marks the main flows and stands for code that everything uses.

| Command | Runs |
|---|---|
| `pnpm e2e:changed` | the tests for what is not committed yet, new files included |
| `pnpm e2e:changed --since main` | the tests for everything since the branch left `main` |
| `pnpm e2e:changed @cart` | one part |
| `pnpm e2e` | everything |

Further arguments after `--` go to Playwright. The script:

1. lists all tests once as JSON; stops when a test has no tag of the map, because it would never be chosen;
2. finds the changed files; app code gives tags, test code gives the spec files that `--only-changed` finds. A sign-in setup or a data file of the tests, for which it finds none, needs a line in the map;
3. stops when a file is in no area and not ignored, and names it, so that the agent adds the line;
4. says which tests it chose and why, and runs them through `--test-list`.

It ends with 0 only when tests ran and passed, or when every changed file is ignored. No change at all (the message names `--since`), an unknown file, or an area without tests is an error with its own message.

The agent works like this: `--last-failed` while it mends a failing test, `pnpm e2e:changed` once at the end of the task, never `pnpm e2e` unless the user asks. The block in `AGENTS.md` says this in a few lines, so that an agent without the skill keeps to it too.

Choosing by area can miss an effect on another part. The full run before the merge is there for that. The skill recommends it for `pre-push` or CI, not `pre-commit`: an agent commits several times in a task.

### Putting it into a project

Read the tests and the folders, propose the areas (few, named after what a person does) and the map, and wait for the answer. Then run `setup.py`, add the tags, and compare: the sum of all areas has to be the full suite. Rewriting old tests is not part of this; a test is brought into form when its part is changed.

## Decided by the owner

- One skill that contains the choice of cases.
- Tests that hit what matters, and not more of them than needed.
- Agents run only the part they changed. The owner sets up the full run.
- Readable tests that follow best practice. The flow test the owner sent is an idea to draw from, not the template.

## My calls

- The name `playwright-e2e` and the category `testing`.
- For any project with `@playwright/test` and Node 20 or later, not only for the architecture family. Playwright 1.56 or later, the first with `--test-list`.
- Tags and a map, a script in Node, and stopping at an unknown file.
- The block in `AGENTS.md`.
- The proof with a planted fault for every new case. It costs a rebuild where tests run against a build.
- The full run belongs in `pre-push` or CI.

## How we know that it works

- pytest with made-up projects and a stand-in for Playwright: choice by tag, union, new and deleted files, unknown file, test without a tag, nothing changed, the exit codes. No browser, no network.
- A trial with a cheap model on a small app, with and without the skill: does the test catch planted faults, how many tests are written, and was the full suite run? These runs use the owner's plan: the number is agreed first.

## Left to the builder

The matching of patterns, the wording of messages, how the script finds the config and the package manager, and the examples in `writing.md`.
