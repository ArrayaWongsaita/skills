---
summary: The architecture skill family (arch-*) and its contract: how it is split, which design is current
covers: [skills/architecture/arch-core/template/contract.md, skills/architecture/arch-core/SKILL.md, skills/architecture/arch-domain/SKILL.md, skills/architecture/arch-application/SKILL.md, skills/architecture/arch-prisma/SKILL.md, skills/architecture/arch-nestjs/SKILL.md, skills/architecture/arch-nextjs/SKILL.md]
about: [skills/architecture]
---
## Rules
- One skill for each concern and one for each stack, so that an edit touches one skill. Do not merge `arch-domain` with `arch-application`, or two stack skills.
- A stack skill never relies on another stack skill. It may rely on `arch-core` and on `arch-application`.

## Decisions
- Why the family is split this way, and what was dropped: "Approaches considered" in the [contract 1.0 design](../docs/superpowers/specs/2026-12-25-architecture-contract-1-design.md).
- The UI of a subject stands in `src/features/` and not in its module: "Approaches" in the [Next.js design](../docs/superpowers/specs/2026-12-26-arch-nextjs-design.md).
- Cryptography becomes a skill of its own for all stacks and does not go into `arch-nestjs`: "Not goals" and section 7 of the [NestJS design](../docs/superpowers/specs/2026-12-25-arch-nestjs-design.md).
- No skill for readable code. `readable-code` was removed on 2027-01-01: in trials of its redesign on general TypeScript, one sentence in the request, "Write code that is short, easy to read, and says what it means.", saved 61 % (DeepSeek) and 78 % (Claude) of the lines that the skill saved, and Claude needed 47 % more tokens with the skill. Dropped: the redesign, on the branch `feat/readable-code-redesign` (PR #95).

## Pitfalls
- The designs of contract 1.0, `arch-domain`, `arch-application`, `arch-prisma` and `arch-nestjs` do not say that contract 2.0 changed them. Saving with a version, a store in memory beside a database, and the queue of events are gone. Read the [contract 2.0 design](../docs/superpowers/specs/2026-12-26-architecture-contract-2-design.md) first.
