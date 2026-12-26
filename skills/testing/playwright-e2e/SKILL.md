---
name: playwright-e2e
description: Use when writing, changing or reviewing end-to-end tests with Playwright, when deciding which cases of a change need such a test, when tests pass although the app is broken, when a suite has too many tests or takes too long, or when only the tests of the changed part should run.
---

# End-to-end tests with Playwright

An end-to-end test is slow to run and has to be kept for years. Write one only for a fault that would hurt somebody and that no test catches yet, write it so that a reviewer understands it at once, and run only the tests of what you changed.

Talk with the user in their language. Code and test titles are in the language that the project's tests use.

All paths below are relative to this skill's base directory, written `<skill>/…`.

**No `areas.json` in the folder of the tests?** Then the project cannot run a part yet. When the user wants that, follow `<skill>/references/start.md`. When they only asked for a test, do steps 1 and 2, run the test files you touched by name, and offer it at the end.

## Step 1: Choose the cases

Do this before any test code. Read the change and the tests of that part. For each thing that could break, ask: **what does a person lose, and which test fails today?**

| Answer | Then |
|---|---|
| a test fails already | nothing to do |
| a unit test can catch it, such as a rule or a sum with many cases | write it there |
| nobody loses anything worth a test | leave it, and say so |
| no test fails, but one passes this point | add an `expect` there |
| no test fails, and none passes this point | write a new test |

Look at these first:

- money and amounts
- data that gets lost, or that the wrong person sees
- what has to survive a step to another page, a reload or a sign-in
- an action that cannot be undone
- a refusal: what must not go through, and what the person is told

In a flow, check after each step **what would be wrong if that step had failed**, not only that the next page came up. A made-up shop had seven green tests, and signing in emptied the cart: the tests looked at the address of the checkout page, not at the amount on it.

Show the choice as a short table (fault, caught by, what you do) and go on. Ask only when you cannot know whether a behaviour is meant.

## Step 2: Write, and see it fail

Read `<skill>/references/writing.md` before you write the first test. In short: the title says condition and result, `expect` stands in the test, the values that decide the result can be seen there, and there is no `if`, no loop and no waiting for a fixed time.

**Prove each new case, also when it is one more `expect`:**

1. Run the test: it passes.
2. Plant the fault from your table in the app's code, as small as possible.
3. Run the test again. It has to fail, at the `expect` that is meant for this fault. If it passes, it guards nothing: mend the test.
4. Take the fault out by undoing exactly that edit. Do not use `git checkout` or `git stash`: they can take other work with them.
5. Run it once more: it passes.

Where the tests run against a build, build again after steps 2 and 4. When a fault cannot be planted, say so in the report.

## Step 3: Run the part

Every test has the tag of one or more areas, and `areas.json` says which code belongs to which area:

```json
{
  "areas": {
    "@cart": ["app/shop/cart/**", "lib/cart.ts"],
    "@checkout": ["app/shop/checkout/**"],
    "@main": ["app/layout.tsx", "lib/auth/**", "e2e/login.setup.ts"]
  },
  "ignore": ["docs/**", "**/*.md"],
  "setupProjects": ["setup"]
}
```

`@main` marks the few main flows and stands for code that everything uses. A test that crosses areas has the tag of each. `setupProjects` names the Playwright projects that only prepare, such as a sign-in.

| Command | Runs the tests |
|---|---|
| `pnpm e2e:changed` | for what is not committed yet |
| `pnpm e2e:changed --since main` | for everything since the branch left `main` |
| `pnpm e2e:changed @cart` | of one area |
| `pnpm e2e:changed --last-failed` | of what is not committed yet that failed in the last run |
| `pnpm e2e` | all |

With npm, put `--` before the first flag: `npm run e2e:changed -- --since main`. Another Playwright configuration is given with `--config`.

- **While you mend a test,** run `--last-failed`, or that one file.
- **At the end of the task,** run `pnpm e2e:changed` once, or `--since` when you have committed.
- **Never run the whole suite** unless the user asks. It belongs before a merge, in `pre-push` or CI. In `pre-commit` it would run several times in a task.

Exit code 2 means that nothing was run. That is not a pass:

| It says | Do |
|---|---|
| a file belongs to no area | add it to the area whose tests would notice a fault in it. Use `ignore` only for what no test could notice |
| a test has no tag of an area | give it one |
| no test has the tag of an area | go back to step 1 for that area. When it needs no test, say so in the report |
| nothing is uncommitted | use `--since` |
| Playwright does not find a test by its title | mend the title as it says |
| an argument leaves no test, such as `--last-failed` when nothing failed | run without it |

## Report

Keep it short:

- the cases, and the test that guards each, with "seen to fail" or why not
- what you left without a test, and why
- tests of this part that catch nothing of their own. Delete them only when the user agrees
- which tests were run, and that the whole suite was not

## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a script error, a validator error that was wrong, a brief that misled a subagent, a limit or rule that did not fit real content), keep a list in the conversation and add one line as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the script, brief or rule> · <stage>`

A subagent's `Skill problem:` line goes in too. At the end of the run, if any line has no ` → ` mark yet, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. Then mark each line the offer covered: ` → <issue URL>` once reported, or ` → not reported (<date>)` if the user declined or dropped it. A marked line is never offered again. If `report-skill-issue` is not installed, list the unmarked lines in your final report instead.
