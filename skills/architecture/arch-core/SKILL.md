---
name: arch-core
description: Use when starting a TypeScript project in the owner's architecture, scaffolding or updating its checkers, or asking where a file belongs, what a file-name suffix means, or which dependency a layer may have.
---

# Architecture core

The shared base of the architecture skills: the contract (layout, file suffixes, dependency rules), the checkers that enforce it, and the project template. It is the owner's house style (Clean Architecture, DDD, functional core with an imperative shell), not a result of experiments. The checkers are automated checks of the architecture, so a rule that a tool can test is tested, not only written down.

## Start or update a project

```bash
python3 <skill>/scripts/scaffold.py <project-folder>
```

It creates what is missing and prints a JSON report: `created`, `updated`, `kept`, `unchanged`, `installed`. A file the project changed is never overwritten (it is under `kept`); an unchanged older copy is replaced. The contract is the exception: it is always replaced by the skill's version. Run it again after the skill is updated. It runs `pnpm install` when a package file was created or updated, or when `node_modules` is missing; `--skip-install` leaves that to you.

If it stops because the contract's MAJOR version differs, read the new `contract.md` in the skill's `template/`, bring the project's code in line with it, then run it again with `--upgrade-major`. If the project is ahead of the skill, update the skill.

## What the project gets

- `docs/architecture/contract.md`: the rules. Read it before you write or move a file.
- `pnpm check` runs, in order: `typecheck`, `names` (each folder holds one kind of file, and every file name ends with that kind, such as `.entity.ts` or `.use-case.ts`), `casts` (no `value as Email` in `domain/` or `application/`; value object files may apply a brand), `arch` (dependency rules, no circular imports and no npm package in `domain/` or `application/`, by `dependency-cruiser`), `test`.
- `src/shared/results/result.type.ts` (`Result`, `accept`, `reject`, `isAccepted`, `isRejected`) and `src/shared/predicates/is-missing.predicate.ts` (`isMissing`, `isPresent`), each with a test.

Run `pnpm check` after every change that adds, moves or renames a file, and read each failure: the message names the rule and the file.

## Which skill for which work

Domain, application, infrastructure and presentation work each have their own skill. Use the one whose description matches the folder you are in, and `readable-code` for how conditions are written in any layer. When none is installed for a layer, follow the contract file.

## Limits

- The checkers read imports and file names, not meaning: a use case in the wrong module passes if its imports are legal.
- `casts` reads lines, so it can report a harmless match or miss an unusual cast such as `<Email>value`; leave a harmless match and say why.
- A project that edits `package.json` keeps its copy, so a new template dependency does not arrive by itself: compare with the skill's `template/package.json`.
- The contract does not solve a crash between charging and saving, concurrent stock reservation, or a unit of work across aggregates. When your design meets one, say so and choose a handling; do not copy a pattern that ignores it.
- The dependency rules assume the folder layout of the contract. A project that uses another layout needs its own rules.

## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a script error, a checker that was wrong, a rule that did not fit real code), add one line to a list you keep in the conversation as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the script, checker or rule> · <stage>`

On resume, read the list first. At the end of the run, if any line has no ` → ` mark yet, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. Then mark each line the offer covered: ` → <issue URL>` once reported, or ` → not reported (<date>)` if the user declined or dropped it. A marked line is never offered again. If `report-skill-issue` is not installed, list the unmarked lines in your final report instead.
