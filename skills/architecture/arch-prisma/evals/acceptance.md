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
