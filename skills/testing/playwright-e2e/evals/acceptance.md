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
| 6 | Commands, flags, fields and the example map in the texts are those of the scripts | `test_skill_md.py` |

By hand, on 2026-12-27: the script with Playwright 1.56.0 and 1.66.1, a setup project and two browser projects; what pnpm, npm, yarn and bun hand over to it; both examples of `writing.md` against `fixtures/shop`. There, all 9 tests of the fixture pass when signing in empties the cart; the flow of `writing.md` fails at the amount.
