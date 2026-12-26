# Acceptance checks

What `playwright-e2e` must do, and where each check is tested. The Python tests use made-up projects and a stand-in for Playwright: no browser, no network, no model.

```bash
uv run --no-project --python 3.12 --with pytest pytest skills/testing/playwright-e2e/tests -q
```

| # | Check | Tested in |
|---|---|---|
| 1 | Changed app code runs the tests with the tag of its area, each once; brackets in a path are letters | `test_choose.py` |
| 2 | Nothing is run, and the exit code is 2, for a file or a test without an area, an area without tests, a wrong map, tests that do not compile, or when nothing changed | `test_choose.py`, `test_changed_files.py` |
| 3 | Commits of a branch, open work, new, deleted and moved files count, also those beside the project in its repository | `test_changed_files.py` |
| 4 | Changed test code runs the test files that import it. A sign-in setup or a data file, which no test imports, needs an area | `test_changed_files.py` |
| 5 | `setup.py` keeps what the project has, changes nothing on a second run, and refuses before it writes | `test_setup.py` |
| 6 | Nothing passes without its tests: titles that Playwright would not find, `--last-failed` without a failure, a forgotten `test.only`, a setup file changed beside a spec | `test_choose.py`, `test_changed_files.py` |
| 7 | Commands, flags, fields and the example map in the texts are those of the scripts | `test_skill_md.py` |

A reviewer found the holes behind check 6 with real Playwright, which ends with 0 when a line of `--test-list` fits no test. The cases were repeated there after the fix, with 1.56.0 and 1.66.1. The trial below ran on the version before it.

By hand, on 2026-12-27: the script with Playwright 1.56.0 and 1.66.1, a setup project and two browser projects; what pnpm, npm, yarn and bun hand over to it; both examples of `writing.md` against `fixtures/shop`. There, all 9 tests of the fixture pass when signing in empties the cart; the flow of `writing.md` fails at the amount.

## Trial (2026-12-27)

`scenarios.md` has the messages. Four runs, once each, all with DeepSeek V4.1 Flash (October release) at `max` in Vibe. One run each is a first impression, not a measurement.

| | 1. Feature, without | 1. Feature, with | 2. Fault, without | 2. Fault, with |
|---|---|---|---|---|
| Planted faults caught | 3 of 5 | **5 of 5** | 1 of 1 | 1 of 1 |
| New tests | 7 | 5 | 1, and one `expect` | none, one `expect` |
| Runs of the whole suite | 5 | **0** | 5 | **0** |
| Tests run in all | 104 | **36** | 53 | **7** |
| Tokens in all, mostly cached | 0.70 million | 1.31 million | 0.59 million | 0.54 million |

The two faults that went through without the skill: signing in on the way to the checkout loses the discount, or the cart. The test signed in before it filled the cart. The second of these was planted beside the four of the scenario.

With the skill, both workers read it, planted a fault for every case, and left the whole suite alone. The proofs cost tokens in the feature: 8 of its 14 runs are single tests that were meant to fail. The shop has 9 quick tests; in a project with a slow suite the difference in time is larger, but that was not measured.
