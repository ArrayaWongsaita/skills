# Working in this repo

This repo holds Agent Skills. Agents run them in other projects, and problems found in those runs come back as issues in the private repo `ArrayaWongsaita/skills-issues`.

## Layout

Each skill lives in `skills/<category>/<name>/`:
- `SKILL.md`: the skill. Its frontmatter `name` matches the folder name.
- `references/`: the briefs and contracts that `SKILL.md` links to.
- `scripts/`: stdlib Python, 3.11 or later. Each script puts its own folder on `sys.path`. `readable-code` has Node scripts, because they read code with the `typescript` package of the project.
- `tests/`: pytest. `conftest.py` puts `scripts/` on `sys.path`.
- `template/` (project-wiki): `wiki.py` and the block for `AGENTS.md`. `setup.py` puts them into a project and always replaces the project's copies, so no older version is recorded here.
- `template/` (playwright-e2e): `e2e-changed.mjs` and the block for `AGENTS.md`, put into a project by `setup.py` in the same way.
- `template/` (vitest-unit): three scripts and the block for `AGENTS.md`, in the same way.
- `evals/acceptance.md`: the acceptance checks.
- `skills/architecture/`: the architecture skill family. `arch-core/template/contract.md` is the versioned contract, `contract-versions.json` records each version, a skill that relies on the contract or on another skill carries `reviewed-against.json`, and `scripts/` and `tests/` check them.

Designs and implementation plans are in `docs/superpowers/specs/` and `docs/superpowers/plans/`. Each one records what was decided on its date, and later ones reverse parts of it without a note in the old file: where a document and a skill disagree, the skill is right. The teaching skills that some of them describe (`course-research`, `slide-design`, `react-slides`, `part-slides`, `course-builder`) are gone.

Skills are installed from GitHub with `npx skills`, which copies each one into `~/.agents/skills/<name>` and links `~/.claude/skills/<name>` to that copy (`~/.agents/.skill-lock.json` records the source and the install date). A change in a checkout of this repo reaches an agent only after it is merged into `main` on GitHub and the installed copy is updated (`npx skills update`, or install the skill again). Test a change against a checkout, not against the installed copy, which can be older than `main`.

## Tests

Run the tests of every skill you change, from the repo root:

```bash
# report-skill-issue
uv run --no-project --python 3.12 --with pytest pytest skills/meta/report-skill-issue/tests -q
# opencode-delegate
uv run --no-project --python 3.12 --with pytest pytest skills/meta/opencode-delegate/tests -q
# vibe-delegate
uv run --no-project --python 3.12 --with pytest pytest skills/meta/vibe-delegate/tests -q
# cmd-delegate
uv run --no-project --python 3.12 --with pytest pytest skills/meta/cmd-delegate/tests -q
# claude-advisor
uv run --no-project --python 3.12 --with pytest pytest skills/meta/claude-advisor/tests -q
# foreman
uv run --no-project --python 3.12 --with pytest pytest skills/meta/foreman/tests -q
# project-wiki
uv run --no-project --python 3.12 --with pytest pytest skills/meta/project-wiki/tests -q
# consultant
uv run --no-project --python 3.12 --with pytest pytest skills/meta/consultant/tests -q
# readable-code (pnpm): run the pnpm line first, its tests are skipped without it. Its page for architecture projects is also checked by the tests of architecture
pnpm --dir skills/coding/readable-code/tests/project install --frozen-lockfile
uv run --no-project --python 3.12 --with pytest pytest skills/coding/readable-code/tests -q
# playwright-e2e (needs Node)
uv run --no-project --python 3.12 --with pytest pytest skills/testing/playwright-e2e/tests -q
# vitest-unit (pnpm): run the pnpm line first, its tests are skipped without it
pnpm --dir skills/testing/vitest-unit/tests/project install --frozen-lockfile
uv run --no-project --python 3.12 --with pytest pytest skills/testing/vitest-unit/tests -q
# architecture (pnpm): run the pnpm line first; the checks need all four node_modules. The PostgreSQL tests need Docker and the browser tests need Chrome: they are skipped without it
pnpm --dir skills/architecture/arch-core/template install --frozen-lockfile && pnpm --dir skills/architecture/tests/prisma-project install --frozen-lockfile && pnpm --dir skills/architecture/tests/nestjs-project install --frozen-lockfile && pnpm --dir skills/architecture/tests/nextjs-project install --frozen-lockfile
uv run --no-project --python 3.12 --with pytest pytest skills/architecture/tests -q
```

Tests never call GitHub or a model provider.

## Conventions

- **Language:** code, comments, docs, commit messages and issues are in English.
- **Commits:** use Conventional Commits with the skill as the scope, such as `fix(foreman): …` or `feat(report-skill-issue): …`. Make one commit per change.
- **JavaScript:** templates, scripts and docs use `pnpm`, not `npm`.
- **Runs against a real model:** they use up the owner's plan. Say how many runs you want and ask before the first one.

## A new skill

Every skill has a `## Reporting problems with this skill` section, so the problems found in real runs reach `skills-issues`. Use the text below. Put the skill's own work folder in place of `<work folder>`. A skill without a work folder keeps the list in the conversation instead. The architecture skills are read together, so they carry one short sentence in this section instead of the text below.

```markdown
## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a script error, a validator error that was wrong, a brief that misled a subagent, a limit or rule that did not fit real content), append one line to `<work folder>/skill-problems.md` as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the script, brief or rule> · <stage>`

A subagent's `Skill problem:` line goes in too. On resume, read the file first. At the end of the run, if any line has no ` → ` mark yet, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. Then mark each line the offer covered: ` → <issue URL>` once reported, or ` → not reported (<date>)` if the user declined or dropped it. A marked line is never offered again. If `report-skill-issue` is not installed, list the unmarked lines in your final report instead.
```

Each subagent brief asks for a `Skill problem: <what got in the way, and where>` line in its reply, when something in the brief, a script or a template got in the subagent's way.

`skills/meta/report-skill-issue/tests/test_repo_hooks.py` checks that every `SKILL.md` has the section.

## Changing the architecture contract or a skill others rely on

1. Edit `skills/architecture/arch-core/template/contract.md` and bump its `Contract version:` line: MAJOR for a breaking change of layout, file kinds or rules, MINOR for an addition.
2. Run `python3 skills/architecture/scripts/record_contract_versions.py --note "<why>"` and `python3 skills/architecture/arch-core/scripts/record_template_versions.py`, and commit both JSON files (`contract-versions.json`, `arch-core/template-versions.json`) with the change. The same second command is needed after any change to a file in `arch-core/template/`. For the template of a stack skill, add the skill's name: `python3 skills/architecture/arch-core/scripts/record_template_versions.py arch-prisma`.
3. Run `python3 skills/architecture/scripts/impact.py contract`, review every skill it lists, then set the `contract` value in that skill's `reviewed-against.json` to the new version.
4. Before you rename or remove a heading or file that another skill links, run `python3 skills/architecture/scripts/impact.py <skill-name>`.

The test fails until each review is recorded. It proves a review was recorded and a linked heading still exists, not that the review was right.

## Fixing an issue from `skills-issues`

The `report-skill-issue` skill files these issues. Each one names the skill, the commit that ran, the steps to reproduce and the evidence.

1. **Read the issue:**

   ```bash
   gh issue view <n> -R ArrayaWongsaita/skills-issues --comments
   ```

2. **Work against `main`,** wherever the reported commit is. The issue's `Skill` line says whether the report came from a branch or from a commit that is not on `main`.

3. **Reproduce the problem as a failing test** in the skill's `tests/`, with a minimal, made-up input. If it cannot be reproduced on `main`, ask for what is missing and stop:
   1. On first use only, create the label:

      ```bash
      gh label create needs-info -R ArrayaWongsaita/skills-issues --color d4c5f9 --description "Needs more information to reproduce"
      ```

   2. Label the issue:

      ```bash
      gh issue edit <n> -R ArrayaWongsaita/skills-issues --add-label needs-info
      ```

   3. Comment on the issue with what is missing.

4. **Fix it** on a branch named `fix/<skill>-<slug>`, with a slug in your own words, and run the skill's test command.

5. **Open a PR to `main`** whose description says `Closes ArrayaWongsaita/skills-issues#<n>`.

6. **Link the PR from the issue:**

   ```bash
   gh issue comment <n> -R ArrayaWongsaita/skills-issues --body "Fix: <PR URL>"
   ```

7. **After the merge, if the issue is still open,** close it:

   ```bash
   gh issue close <n> -R ArrayaWongsaita/skills-issues --comment "Fixed in <PR URL>"
   ```

**Privacy:** This repo is public: never copy an issue's paths, logs, course content or project code into a branch name, a commit, a PR or a test fixture.
- Write a minimal, made-up reproduction instead.
- Describe the problem in your own words.
- Refer to the issue only by its number.

<!-- BEGIN:project-wiki (written by the project-wiki skill; edit outside this block) -->

## Project wiki

`wiki/` keeps what the code cannot tell you: rules, decisions with their reasons, and what went wrong.

- **Before you change code,** run `python3 wiki/wiki.py for <files you will touch>` once and read the pages it names. For any other question, start at `wiki/index.md`.
- **When a page and the code disagree:** under Rules the page is right. Under every other heading the code is right: fix the page.
- **Before you finish,** run `python3 wiki/wiki.py check`. Compare each page it lists with the code, correct what is no longer true, and run `python3 wiki/wiki.py checked <page>`.
- **When you work for another agent,** leave that to it: change nothing in `wiki/`, and end your reply with a `Wiki:` line for each thing to add or correct. **When one works for you,** say so in your message, and write the pages yourself.
- **Add a line only** for what the next agent would get wrong after reading the code: a rule from the user, a decision and its reason, an attempt that failed. Most tasks add nothing.
- **Never in the wiki:** work status, such as what was left for later (say that in your reply), secrets, what the code or a document already says, or a reason nobody gave you: write "reason not known" instead.
- Put project knowledge here, not in your private memory.

<!-- END:project-wiki -->
