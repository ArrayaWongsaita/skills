<!-- BEGIN:playwright-e2e (written by the playwright-e2e skill; edit outside this block) -->

## End-to-end tests

- **Run only what you changed:** `{name}` once, at the end of a task. While you mend a failing test: `{command} --last-failed`. For work that is committed: `{command} --since <main branch>`.
- **Never run the whole suite** (`{all}`) unless the user asks. It runs before a merge.
- **When it names a file that belongs to no area,** add the file to `{tests}/areas.json`, under the area whose tests would notice a fault in it.
- **Before you add or change a test,** use the `playwright-e2e` skill. Add a test only for a fault that no test catches yet.

<!-- END:playwright-e2e -->
