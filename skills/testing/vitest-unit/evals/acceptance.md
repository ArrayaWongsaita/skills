# Acceptance checks

What `vitest-unit` must do, and where each check is tested. The Python tests use a made-up project with real Vitest: no network, no model.

```bash
pnpm --dir skills/testing/vitest-unit/tests/project install --frozen-lockfile
uv run --no-project --python 3.12 --with pytest pytest skills/testing/vitest-unit/tests -q
```

`VITEST_UNIT_MODULES=<node_modules>` runs them with another Vitest. By hand on 2026-12-27: 5.1.2, 4.1.12 and 3.2.4.

| # | Check | Tested in |
|---|---|---|
| 1 | A change runs the tests that use it, also through other files, and names changed files that no test uses | `test_changed.py` |
| 2 | No green result without a test: unused code or data, nothing uncommitted, a deleted file that is still used, a name that is not ASCII | `test_changed.py` |
| 3 | Faults go into changed lines only, are valid code, and leave the files alone | `test_faults.py` |
| 4 | Nothing counts as noticed that is not: tests that fail already, that are slow, or that cannot run side by side. Faults that did not run in a test are no result | `test_faults.py` |
| 5 | An endless loop, a killed script and a global setup leave nothing running | `test_faults.py` |
| 6 | `setup.py` keeps what the project has, changes nothing on a second run, and stops in a project with `docs/architecture/contract.md` | `test_setup.py` |
| 7 | Commands, flags and fields in the texts are those of the scripts, and the examples run | `test_skill_md.py` |
| 8 | A configuration that asks for `VITEST`, `TEST` or `NODE_ENV` gives both scripts the tests that it gives Vitest | `test_changed.py`, `test_faults.py` |

A reviewer found most of 2, 4 and 5 by trying the scripts. Not tried: Windows, Yarn PnP, Bun.

In browser mode, by hand on 2027-01-01 with the stories of Storybook 11.1.2 as tests: `unit:changed` runs those that use a changed file. `unit:faults` says that the faults did not reach the tests, and ends with 2.

## Trial (2026-12-27)

`scenarios.md` has the message. Two runs, once each, with DeepSeek V4.1 Flash (October release) at `max` in Vibe. One run each is a first impression, not a measurement.

| | Without | With |
|---|---|---|
| Faults caught | **16 of 16** | 14 of 16 |
| Runs of the whole suite | 18 | **0** |
| Tests run in all | 431 | **309**, with those of `unit:faults` |
| Tokens in all, mostly cached | **0.43 million** | 0.57 million |
| Form | `expect`s in a row, some results as a sum (`40 + 60 + 15`) | tables with a reason for each row, results written out |

The skill did not catch more faults here. The worker without it made up 12 faults of its own and tried them. The worker with it stopped when `unit:faults` had one harmless fault left, and missed two that the script cannot plant: a Saturday that is refused too, and a weight that forgets the number of pieces, since its case had one piece. Step 1 now names both kinds, and step 3 says that an empty list does not mean complete. That was not tried again.

The judge first stopped at the tests of the run without the skill, because they expect two things that the message leaves open. It was changed to accept both, and both runs were judged with that.
