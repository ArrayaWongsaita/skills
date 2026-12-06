# readable-code Implementation Plan

**Goal:** Add the `readable-code` skill (build item 2 of `docs/superpowers/specs/2026-12-06-architecture-skill-family-design.md`) with a checker script, recorded against contract 0.1.0.

**Spec:** the design above; the owner approved the short design in conversation: named predicates instead of `!x` and null comparisons, the opposite named as a word for a negated condition, a rename instead of a comment, full strictness only in domain and application, and a checker that reports (never rewrites).

## Global Constraints

- Stdlib Python 3.11+, tests in pytest under `skills/architecture/tests/`, English text, Conventional Commits scoped `readable-code`, one commit per change.
- `SKILL.md` frontmatter `name` equals the folder name, plain-scalar frontmatter (no `: ` or ` #` inside a value), under 500 lines, with the `## Reporting problems with this skill` section (no work folder: the list stays in the conversation).
- The skill depends on the contract section `Results and predicates` and on contract version 0.1.0: `reviewed-against.json` records both.
- Baseline (no skill): all four runs used `!x`, `=== null`, `== null` or `!isX(...)` in conditions; two Haiku runs added 11 and 18 lines of explanatory comments.

## Tasks

1. **Checker.** `skills/architecture/readable-code/scripts/check_readable.py <path>...` reports, per `.ts` file, findings `file:line: <code> <message>` with codes `not`, `null-compare`, `ternary`, `comment`; skips `*.spec.ts`, `*.test.ts`, `node_modules`, and files ending `.predicate.ts`; ignores text inside quotes; exit 1 when any finding, else 0. Tests in `test_check_readable.py`: each code fires; `!==`, `?.`, `??` and `a !== b` do not; a quoted `"!"` does not; `.predicate.ts` and spec files are skipped; a directory is walked; exit codes.
2. **Skill files.** `SKILL.md`, `reviewed-against.json`; a test `test_skills.py` that every `skills/architecture/*/SKILL.md` has a name equal to its folder, fewer than 500 lines, the reporting section, and a `reviewed-against.json` whose record the existing checker accepts.
3. **Behaviour check.** Run the baseline task and one new task with the skill (Sonnet x3, Haiku x3) and count checker findings; read every file; fix wording until findings are gone without new failures.
