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
- `readable-code` is for TypeScript in any project and stands outside of the family. How the core of an architecture project is written stands in its `references/architecture.md`, because the contract asks there for what the skill calls too long elsewhere: a name for each condition, and constants on top.

## Pitfalls
- The designs of contract 1.0, `arch-domain`, `arch-application`, `arch-prisma` and `arch-nestjs` do not say that contract 2.0 changed them. Saving with a version, a store in memory beside a database, and the queue of events are gone. Read the [contract 2.0 design](../docs/superpowers/specs/2026-12-26-architecture-contract-2-design.md) first.
