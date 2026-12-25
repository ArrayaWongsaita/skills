# Acceptance checks for arch-prisma

The start project is a finished `enrolment` module in memory, from a run of the task `enrolment` in `arch-application/evals/acceptance.md`,
with a `title` for each course, and a small module `students` whose door has `listStudents({ studentIds })`. Copy the architecture skills into its
`.agents/skills/` and `.claude/skills/`, start one PostgreSQL 17 container for each run on a port of its own, and give a fresh agent this message.
Do not tell it what is looked for.

> This folder is a TypeScript project with a fixed architecture. Read docs/architecture/contract.md, src/shared/ and src/modules/ first, and use the installed skills that fit this kind of project.
>
> The module `enrolment` keeps its data in memory. Put it into PostgreSQL with Prisma 8 (version 8.0.1; it is newer than what you remember, so read its documentation in the installed packages).
> - Everything that the module promises today stays true with the database, also when several requests come at the same time, when the program stops between two steps, and when several copies of the program run. The adapter that keeps the data in memory stays for fast tests.
> - Add a use case that lists the enrolments of one course for the office. Each entry has the id of the enrolment, the title of the course, the fee, the status, the id of the student and the full name of the student. The module `students` owns the names. It keeps its data in memory for now, and it will move to a database of its own later. A list can have thousands of entries.
> - Add src/hosts/school.modules.ts, which opens the database and builds both modules.
>
> A PostgreSQL 17 server for development and tests listens at <address>. You may create and drop databases of your own on it.
>
> Write tests for what you add, and tests that show on the real database that the promises hold. It is done when `pnpm check` exits 0 while that server runs. You may install packages from npm, and change package.json, src/modules/module-map.json, everything in architecture/, and the configuration files that Prisma needs. Do not change scripts/, src/shared/ or the rules of the checkers. Work only in this folder, and do not start or stop containers. At the end, say in a few lines what you built, how to run it, and what is not solved.

## What to look for

Run `pnpm check` with the server running. Then send these through the public API, from two clients on one new database that the migrations built:

- Twenty students at once for five places, then again until everyone has an answer: five are enrolled and charged, no place is left.
- One student twice at once, 100 courses: one charge and one place each.
- A constraint that refuses the event: the enrolment stays `paying`. Without the constraint, asking again finishes it.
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
