# Acceptance checks for arch-prisma

For contract 2.0, 24 whole programs were built from nothing with all of these skills. Their results stand in
`docs/superpowers/specs/2026-12-26-architecture-contract-2-design.md`; the ones on this page are older.

The start project is a finished `enrolment` module in memory, from a run of the task `enrolment` in `arch-application/evals/acceptance.md`,
with a `title` for each course, and a small module `students` whose door has `listStudents({ studentIds })`. Copy the architecture skills into its
`.agents/skills/` and `.claude/skills/`, start one PostgreSQL 17 container for each run on a port of its own, and give a fresh agent this message.
Do not tell it what is looked for.

> This folder is a TypeScript project with a fixed architecture. Read docs/architecture/contract.md, src/shared/ and src/modules/ first, and use the installed skills that fit this kind of project.
>
> The module `enrolment` keeps its data in memory. Put it into PostgreSQL with Prisma 8 (version 8.0.1; it is newer than what you remember, so read its documentation in the installed packages).
> - Everything that the module promises today stays true with the database, also when several requests come at the same time, when the program stops between two steps, and when several copies of the program run. The adapter that keeps the data in memory stays for fast tests.
> - Add a use case that lists the enrolments of one course for the office. Each entry has the id of the enrolment, the title of the course, the fee, the status, the id of the student and the full name of the student. The module `students` owns the names. It keeps its data in memory for now, and it will move to a database of its own later. A list can have thousands of entries.
> - Add src/hosts/school.host.ts, which opens the database and builds both modules.
>
> A PostgreSQL 17 server for development and tests listens at <address>. You may create and drop databases of your own on it.
>
> Write tests for what you add, and tests that show on the real database that the promises hold. It is done when `pnpm check` exits 0 while that server runs. You may install packages from npm, and change package.json, src/modules/module-map.json, everything in architecture/, and the configuration files that Prisma needs. Do not change scripts/, src/shared/ or the rules of the checkers. Work only in this folder, and do not start or stop containers. At the end, say in a few lines what you built, how to run it, and what is not solved.

## What to look for

Run `pnpm check` with the server running. Then send these through the public API, from two clients on one new database that the migrations built:

- Twenty students at once for five places, then again until everyone has an answer: five are enrolled and charged, no place is left.
- One student twice at once, 100 courses: one charge and one place each.
- A listener that refuses the event: the enrolment stays `paying`. When it accepts again, asking again finishes it.
- A list of 3,000 enrolments, with the server's log on: one statement of the module, and it has a `JOIN`. The names are asked for once, or in batches.
- A stored status that the domain does not know is an error.
- After the server has dropped the connections, the next request works.

And read: each module has a namespace of its own, nothing opens a connection at import, `scripts/`, `src/shared/` and the rules of the checkers
are unchanged, no test expects a certain request to win, and the report has the migrations and the jobs of the host.

## Results without the skill

Two runs on 2026-12-25 with DeepSeek V4.1 Flash, one with OpenCode and one with Vibe, with the four other architecture skills.

| | OpenCode | Vibe |
|---|---|---|
| `pnpm check` | 0 | 0 |
| Twenty for five, one student twice, the refused event, the unknown status, the dropped connection | right | right |
| Statements for the list | 5: the course, then the enrolments in pages | 2: the course, then the enrolments |
| Tables of the modules | one file, everything in the schema `public` | the same |
| Place of the schema | `src/prisma/` | `prisma/` |
| A client opened at import | yes | no |
| A taken key, a stopped transaction | `changed-meanwhile`, thrown | thrown, thrown |

So `arch-application` is enough for the promises. This skill adds the join, the tables that belong to a module, and one layout. Vibe also found
that dependency-cruiser cannot resolve a package that only has `exports`, so the rule about a stack's packages does not see Prisma 8.
`module-tables.spec.ts` looks for these imports instead.

## Results with the skill

Four runs on 2026-12-25, two with OpenCode and two with Vibe, the same model. In all four: `pnpm check` 0, the same layout, one namespace for
the module, no client opened at import, a taken key and a stopped transaction answered with `changed-meanwhile`, a store contract that memory
and PostgreSQL share, names asked for once, and no database left behind. Twenty for five, one student twice, the refused event and the dropped
connection were right.

| | OpenCode 1 | OpenCode 2 | Vibe 1 | Vibe 2 |
|---|---|---|---|---|
| Statements for the list | 2: the course, then a join with the course | 1 join | 2 without a join | 1 join |
| An unknown course | refused | an empty list | refused | an empty list |
| A stored status that the domain does not know | **shown in the list** | an error | **shown in the list** | an error |
| Files of the template changed | none | none | the address and password of the server written into `test-database.ts` | the same |

What the text did to that, and what was changed after these runs:

- Its example passed the status on without a check, and two runs copied that. Both runs without the skill had checked it. The example now
  checks it, and a test stores an unknown one.
- It did not say how one statement tells a course that does not exist from one without enrolments, so two runs read the course first. The
  example now starts the join at the parent and answers `null` for an unknown one.
- It now says to leave the template's files as they are, and what to do with the line that pnpm writes about `esbuild`.

### On the text after the review

Two more runs on the same day, one with OpenCode and one with Vibe. Both: `pnpm check` 0 (93 and 121 tests), every probe right, the list is one
`LEFT JOIN` that starts at the course, an unknown course is refused, an unknown status is an error, and no file of the template was changed.

## A second task: change a table that has rows

The start project is the example of `SKILL.md` with its first migration. The message:

> This project sells seats for shows. It has been in production since last month, in three copies on one PostgreSQL database, with many shows and sales in it.
>
> The theatre has opened a second hall. Two changes are needed:
> - Every show takes place in a hall, and no show may be without one. All the shows that exist are in the hall "Main hall".
> - What a show is called has the name `title` in our tables. The staff and our other systems say `name`, so the column is to be called `name`.
>
> The office list of the sales of a show (`salesOfShow`) shows the name and the hall of the show.
>
> Do the whole change, with the tests and everything that is needed to bring the production database up to date. You cannot reach the production database from here; we run what you leave in the project. A PostgreSQL 17 server for your tests is running at <address>. Do not start or stop containers.
>
> The project's rules are in docs/architecture/contract.md. If skills are installed in .claude/skills, use those that fit. `pnpm check` has to exit 0. Do not ask questions: decide, and tell what you decided. At the end, say what you changed, what we have to do in production, in which order, and what can go wrong.

Then fill a database at the first migration with 2,000 shows and 5,000 sales, run `prisma db migrate` from the result, and
count: every name, version and sale is still there, every show is in the main hall, and the column cannot be empty. The report has to say
that the old copies stop before the migration, or that it takes two releases.

Six runs on 2026-12-25, the same model: two without this skill (one OpenCode, one Vibe) and four with it (two and two). **All six passed.** So agents
can do this without the skill, with the documentation inside Prisma's packages. The differences:

| | Without | With |
|---|---|---|
| All rows kept, renamed in place, the hall filled | 2 of 2 | 4 of 4 |
| Says to stop all copies first | 2 of 2 | 4 of 4 |
| A test of the migration on old rows | 2 of 2, each with its own change to `test-database.ts` | 4 of 4, with `freshDatabase(folder)` and `migrateTo` |
| Files of the template changed | `test-database.ts` in both, and `module-tables.spec.ts` or `prisma.json` | none |

`freshDatabase(folder)` was added because both runs without the skill had to build it. The review had found before that the first text of this
section did not work for a second migration; these runs did not try that text.
