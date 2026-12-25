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

Two files belong to the project, so they stay under `kept` once it has written in them: `src/modules/module-map.json` and `architecture/words.txt`. The contract, `docs/architecture/contract.md`, is always replaced; another document with that name stops the script.

## What the project gets

- `docs/architecture/contract.md`: the rules. Read it before you write or move a file.
- `src/shared/`: `words.ts` (`isMissing`, `isPresent`, `isBlank`, `isEmpty`, `not`), `result.ts` (`accept`, `reject`, `isAccepted`, `isRejected`), `identifier.ts` and `http.ts` (the parts of a route table, `RoutesOf` and others), each with a test.
- `pnpm check`, which stops at the first check that fails:

| Check | Looks at |
|---|---|
| `typecheck` | types, and that every route table fits its module: the fields, and a status for every rejection |
| `names` | the kind at the end of each file name, the folder it is in, and what `module-map.json` and `architecture/stacks/` declare |
| `arch` | which file imports which |
| `lint` | how `domain/`, `application/` and the `.value` and `.ports` files of `src/shared/` are written |
| `test` | the tests |

Run `pnpm check` after every change in `src/`. A message names the file and the rule, and most say what to do instead. When a message is wrong, leave the checkers and their configuration as they are and report it (see below).

The checkers need Node.js 22.18 or later and TypeScript 5.9 or 6. With TypeScript 7, `lint` stops, and with 7.0 `arch` passes without reading a file.

## Connect a stack

A stack is a web framework, a command line or a database. When a skill for it is installed, such as `arch-express`, add that skill's files to the project:

```bash
python3 <skill>/scripts/scaffold.py <project-folder> --from <name of the stack's skill, or the path of its folder>
```

They are the registration in `architecture/stacks/` and the configuration that only this stack reads. Then add the stack's packages with `pnpm add` and follow its skill. When no skill is installed for the stack, write the registration yourself, as the contract describes under Stacks.

## Move a project from contract 0.1.0

`scaffold.py` stops when the contract's MAJOR version differs. On a branch of its own:

1. Run it again with `--upgrade-major`.
2. For every checker and configuration file under `kept`, such as `.dependency-cruiser.cjs` or `tsconfig.json`, copy the template's version over it and put the project's own change back in. With an old copy the old rules go on, and `pnpm check` passes with imports that 1.0 forbids.
3. Take over what `package_json_lacks` and `package_json_differs` list.
4. List every module in `src/modules/module-map.json`, and register each stack in use in `architecture/stacks/`.
5. Move the code, and delete the files under `retired` when nothing uses them any more:

| Contract 0.1.0 | Contract 1.0 |
|---|---|
| a folder per kind in `domain/` and `application/` | no folders there; the file name says the kind |
| `.vo`, `.event` | `.value`, `.events` |
| `.repository` and `.port`, as abstract classes | types in `application/<module>.ports.ts` |
| a use-case class, with `.command`, `.query` and `.rejection` | one function `(request, needs)`, with its request type and rejections in the same file |
| an entity that leaves the module | a type and a function in `application/<name>.view.ts` |
| `infrastructure/adapters/`, `.fake`, `.mapper` | `infrastructure/<technology>/`, with `in-memory` for the fakes; a mapper goes into its adapter |
| `composition/` | `create<Module>(needs)` in `<module>.public-api.ts` |
| `.router`, `.controller`, `.nest-module`, `.cli`, `.request`, `.response` | `presentation/http/` for what HTTP means, `presentation/<stack>/` for the framework |
| `src/shared/predicates/`, `src/shared/results/` | `src/shared/words.ts`, `src/shared/result.ts` |
| `reject(rejection)`, read from `result.error` | `reject("reason", details)`, read from `result.reason` and `result.details` |
| the entry points in `src/hosts/` | `<system>.modules.ts` opens the stores and builds the modules, `<stack>-<system>.host.ts` puts them on one stack |

6. Run `pnpm check`, and fix what it reports until it passes.

If the project is ahead of the skill, update the skill.

## Which skill for which work

A layer or a stack can have a skill of its own. Use the one whose description matches the folder you are in, and `readable-code` for names and conditions in `domain/` and `application/`. When none is installed for a folder, follow the contract.

## Limits

- What `pnpm check` does not see is under Limits in the contract. A passing check does not replace reading the code.
- The contract does not solve a crash between charging and saving, concurrent stock reservation, or a unit of work across aggregates. When your design meets one, say so and choose a handling; do not copy a pattern that ignores it.
- The rules assume the layout of the contract. A project that uses another layout needs its own rules.

## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a script error, a checker that was wrong, a rule that did not fit real code), add one line to a list you keep in the conversation as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the script, checker or rule> · <stage>`

On resume, read the list first. At the end of the run, if any line has no ` → ` mark yet, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. Then mark each line the offer covered: ` → <issue URL>` once reported, or ` → not reported (<date>)` if the user declined or dropped it. A marked line is never offered again. If `report-skill-issue` is not installed, list the unmarked lines in your final report instead.
