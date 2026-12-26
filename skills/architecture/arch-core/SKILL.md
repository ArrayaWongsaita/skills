---
name: arch-core
description: Use when starting or updating a TypeScript project in the owner's architecture, connecting a stack such as Express, NestJS, Next.js or a database to it, moving it to a new version of the contract, or asking where a file belongs, what a file name's ending means, or which file may import which.
---

# Architecture core

The shared base of the architecture skills: the contract (layout, file kinds, rules), the checkers that enforce it, and the project template. It is the owner's house style (modular Clean Architecture with a functional core), not a result of experiments. `pnpm check` tests the rules as far as a tool can.

## Start or update a project

```bash
python3 <skill>/scripts/scaffold.py <project-folder>
```

It creates what is missing, replaces what the project has not changed, runs `pnpm install` when that is needed (`--skip-install` leaves it to you), and never deletes a file. Run it again after the skill is updated. It prints a JSON report:

| Key | Lists | What to do |
|---|---|---|
| `created`, `updated`, `unchanged` | files that are now equal to the template | nothing |
| `kept` | files that the project changed | compare each with its copy in `<skill>/template/`, and take over what is new there |
| `retired` | files that only an older template had | move what still uses them, then delete them |
| `package_json_lacks` | what a kept `package.json` does not have | copy it from `<skill>/template/package.json`, then run `pnpm install`; until then `pnpm check` runs fewer checks |
| `package_json_differs` | scripts that the project wrote differently | keep what the project added to a script, and take over what is new in the template's |
| `installed` | whether `pnpm install` ran | |

`src/modules/module-map.json` belongs to the project, so it stays under `kept` once the project has written in it. The contract, `docs/architecture/contract.md`, is always replaced; another document with that name stops the script. When the MAJOR version of the contract differs, the script stops and says what to do.

Commit what the script brought by itself, also for a stack, before you write a line: a review of the next commit then shows only your own work.

## What the project gets

- `docs/architecture/contract.md`: the rules. Read it before you write or move a file.
- `src/shared/`: `words.ts` (`isMissing`, `isPresent`, `isBlank`, `isEmpty`, `not`, `timeAfter`, `timeBefore`), `result.ts` (`accept`, `reject`, `isAccepted`, `isRejected`), `identifier.ts`, `events.ts` (`publishEvents`, `Outbox`, `ListenersOf`), `jobs.ts` (`forEachInTurn`), `outside.ts` (`askOutside`) and `http.ts` (the parts of a route table, `RoutesOf` and others), each with a test.
- `pnpm check`, which stops at the first check that fails:

| Check | Looks at |
|---|---|
| `typecheck` | types, and that every route table fits its module: the fields, and a status for every rejection |
| `names` | the kind at the end of each file name, the folder it is in, and what `module-map.json` and `architecture/stacks/` declare |
| `arch` | which file imports which |
| `lint` | how `domain/`, `application/` and the `.value` and `.ports` files of `src/shared/` are written |
| `leftovers` | what nobody needs in `domain/` and `application/`: an export that no other file uses, a step that only one file uses, and a function that stands twice in one module |
| `test` | the tests |

`pnpm faults HEAD` stands beside it, because it can take a minute. In the lines that you changed it plants one fault after another, such as a limit that is one higher or a query without its `where`, and names those that no test notices. Run it when the change is done, and do what it says until it names none. A reviewer who runs it with the commit before the change sees where to look first.

Run `pnpm check` after every change in `src/`. A message names the file and the rule, and most say what to do instead. When a message is wrong, leave the checkers and their configuration as they are and report it (see below).

The checkers need Node.js 22.18 or later and TypeScript 5.9 or 6. With TypeScript 7, `lint` stops, and with 7.0 `arch` passes without reading a file.

## Connect a stack

A stack is a web framework, a command line or a database. When a skill for it is installed, such as `arch-nestjs`, add that skill's files to the project:

```bash
python3 <skill>/scripts/scaffold.py <project-folder> --from <name of the stack's skill, or the path of its folder>
```

They are the registration in `architecture/stacks/` and the configuration that only this stack reads. Then add the stack's packages with `pnpm add` and follow its skill. When no skill is installed for the stack, write the registration yourself, as the contract describes under Stacks.

## Which skill for which work

A layer or a stack can have a skill of its own. Use the one whose description matches the folder you are in, and `readable-code` for names and conditions in `domain/` and `application/`. When none is installed for a folder, follow the contract.

## The README

Whoever joins, a person or an agent, reads `README.md` first. It has three short parts, and nothing that gets old:

- what the system does, in two or three sentences
- the commands from a fresh copy to a running program, with the variables that they need
- one line for each module: what it decides, and which others it uses

For the rules it points to `docs/architecture/contract.md`. It lists no folders and no files.

## The report

Begin your final report, and the description of a pull request, with the files to read first. They stand in the order in which they explain the change, at most six: the rule, its steps, the store, the route, the host. GitHub shows them by name, and what stands last is read least.

## Limits

- What `pnpm check` does not see is under Limits in the contract. A passing check does not replace reading the code.
- Two requests for the last piece, and a crash between charging and saving, look right in every file. `arch-application` says how to handle them.
- The rules assume the layout of the contract. A project that uses another layout needs its own rules.

## Reporting problems with this skill

When a script, a check or a rule here is wrong or does not fit, note at once what happened and where. At the end, offer once to report the notes with the `report-skill-issue` skill, or list them in your report when it is not installed.
