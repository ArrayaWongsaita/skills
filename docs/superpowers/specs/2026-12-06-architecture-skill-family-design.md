# Architecture skill family: design

Status: `arch-core` and `readable-code` are built, the rest is not. `2026-12-25-architecture-contract-1-design.md` replaces the parts that its first lines name.

## Intent

The owner builds software to one house architecture and wants agents to build it the same way in every project, with every stack. The architecture is Clean Architecture with DDD, and a functional core with an imperative shell. Code reads like words, so a reader needs almost no syntax knowledge and no comments. The domain never changes when a presentation stack (Express, Nest, Next.js, CLI) or an infrastructure technology (Prisma, Mongo, in-memory) is swapped.

Most work runs through `foreman`: a strong agent supervises, calls these skills, and has weaker agents or other harnesses write the code. So the skills must work for a supervisor that designs and approves, and for workers that each focus on one layer.

## Goals

1. A family of independent skills, one concern each, so a change touches one skill.
2. A recorded dependency between skills, so editing a skill that others rely on flags those others for review. A test fails until the review is recorded.
3. A design skill that runs before code: it fixes context, module boundaries and risks, and writes them down so a new agent can read the system before reading code.
4. Documentation that humans and agents read together: facts generated from code, reasons written by hand.
5. Every rule enforceable by a tool where a tool can check it (dependency rules, file names, core runs without frameworks).
6. Each skill states which rules are house style and which have evidence.

## Non-goals

- A framework or library to install. The skills teach, and ship templates and checkers.
- Formal category theory. The design doc step uses its idea (things, how they compose, what crosses a boundary) in plain words.
- Covering every language. TypeScript first. Other languages are out of scope for now.
- Replacing `foreman`, `part-slides` or `course-builder`.

## Anti-goals (a failure even if it technically works)

- Skills that copy a pattern the research found unsafe (the checkout flow of the e-commerce sample has three known gaps; see Limitations).
- Rules presented as evidence-backed when they are the owner's taste.
- Skill descriptions so alike that an agent picks the wrong one.
- A dependency record that passes without anyone reviewing the dependent skill.

## Constraints

- Repo conventions in `AGENTS.md`: `skills/<category>/<name>/`, stdlib Python 3.11+ scripts, pytest, English text, Conventional Commits scoped by skill, one commit per change, every `SKILL.md` has `## Reporting problems with this skill`.
- Skill format limits from the official guide: `name` at most 64 characters (lowercase, digits, hyphens), `description` at most 1024 characters in third person saying what and when, `SKILL.md` body under 500 lines, references one level deep from `SKILL.md`, a table of contents in references over 100 lines.
- Tests never call GitHub or a model provider.
- The repo is public: no content from the owner's projects in tests or fixtures.

## Evidence the design rests on

Tiers, so each skill can label its rules:

| Tier | What | Where it applies |
|---|---|---|
| Experimental support | Full-word names; explaining variables; names that do not contradict behaviour; a misleading name is worse than a meaningless one | `readable-code` |
| Mixed or thin | Extracting small functions; comments; nesting depth | Stated as guidance, not rule |
| No experiment | DDD, Clean Architecture, functional core, hexagonal, modular monolith | House style: the skills say so |
| One preprint | Repository context files raised agent cost by more than 20% with no gain in success (ETH Zurich, arXiv 2602.11988), measured on issue-fixing | Always-loaded files stay short; detail sits in documents opened on demand |
| Practitioner consensus, no measurement | Modular monolith as the default start; design docs with non-goals and alternatives; docs checked in CI; docs generated where tools can derive them | Used as defaults, labelled as such |

Research on skill authoring (a position paper, not an experiment) says a skill that relies on another skill's internal behaviour or output format is coupled to it, and recommends few, explicit dependencies. A second, ecosystem-scale study (read only through an automatic summary) recommends typed dependency manifests and lockfile-like records. The repo already has the pattern: `part-slides/template-versions.json`, `record_template_versions.py` and a test that fails until the JSON is regenerated.

## Approaches considered

### A. How the family is split

1. **One core skill with domain and application as briefs.** Fewer skills, less description overlap. Rejected by the owner: edits should stay focused on one part.
2. **Independent skills per layer and per stack** (chosen). More skills to keep distinct; mitigated by descriptions tied to paths and file suffixes, and by a thin entry skill.
3. **One skill per rule.** Too many overlapping triggers. Dropped.

### B. How coupling between skills is recorded

1. **Prose notes in each skill** ("see also"). Cheap, nothing fails when it drifts. Dropped.
2. **A shared contract file with a version, a recorded "reviewed against" version in each dependent skill, and a test** (chosen). Mirrors `template-versions.json`. A test proves the review was recorded, not that it was right.
3. **A monorepo package that all skills import.** Skills are copied into other projects one by one, so a shared package does not travel. Dropped.

### C. Who approves the design before code

1. **The owner approves every design.** Safe, but `foreman` runs unattended, and the owner works through it.
2. **The supervisor (`foreman`) approves, logs the decision, and the owner reviews at the end** (chosen by the owner). It reuses `foreman`'s default: where a skill has an approval step for the user, the foreman approves it and writes the decision in `decisions.md`. Risk: the designer and the approver are the same strong model, so the approval must rest on checks that run (see `arch-design`).
3. **Approval per module during the run.** Contradicts `foreman`'s ask-once rule. Dropped.

## The skills

All live under `skills/architecture/`, a new category. Names are provisional.

| Skill | Concern | Trigger in its description |
|---|---|---|
| `arch-core` | The shared contract and project template: folder layout, file-name suffixes, dependency rules, the checkers, the docs scheme, the limitations | Starting a project, or a question about layout, naming or layer rules |
| `readable-code` | Word-like code: named predicates, full-word names, explaining variables | Writing or reviewing code in any layer where readability is the goal |
| `arch-domain` | Entities, value objects, pure rules, rejections, domain events, domain repository interfaces | Work in `modules/*/domain/`, files ending `.entity.ts .vo.ts .rule.ts .rejection.ts .event.ts` |
| `arch-application` | Use cases, commands and queries, technical ports, cross-module adapters, public API, composition | Work in `application/`, `composition/`, files ending `.use-case.ts .command.ts .query.ts .port.ts .public-api.ts` |
| `arch-design` | Design before code: context, language, module boundaries, context map, composition check, risks, alternatives, work split | A new project, module or feature before any code exists |
| `arch-infra-<tech>` | Adapters for one technology: repository, mapper, contract-test run. First: `in-memory`, `prisma` | Work in `infrastructure/`, files ending `.repository.ts` with a technology, `.mapper.ts` |
| `arch-presentation-<stack>` | Host, routes or controllers, request and response mapping, error mapping for one stack. First: `express`, then `nest`, `cli`, `next` | Work in `presentation/` or `hosts/` for that stack |

`readable-code` is separate because it applies in every layer and has the only experimental backing. Strictness differs by layer: strict in domain and application, relaxed in infrastructure and presentation.

## The contract and the dependency record

- `arch-core` holds one `contract.md` (in its `template/`, copied into the user's project) with a semantic version: breaking change of layout, suffix list or dependency rule means MAJOR; an addition means MINOR.
- `skills/architecture/contract-versions.json` records, for each contract version, a content hash and a note. A recorder script (`record_contract_versions.py`, modelled on `record_template_versions.py`) updates it.
- Each dependent skill carries `reviewed-against.json` with the contract version it was last reviewed against and, optionally, which contract sections it relies on.
- A pytest fails when: the contract changed and its version was not recorded; a dependent skill's reviewed version differs from the current one; a skill relies on a contract section that no longer exists.
- `impact.py <skill-or-section>` lists the skills that depend on it. `AGENTS.md` gets the rule: change the contract, run `impact.py`, review each listed skill, record the review.
- Rule that keeps the graph small: skills depend on the contract file only, never on another skill's internals. `foreman` names `arch-design` in its intake text but depends on nothing in it beyond its output heading names.

Known limit: the test proves a review was recorded, not that it was correct. The check that proves a skill works is a fresh agent building a module from it, then running the sample's tools (see Testing).

## The project template (shipped by `arch-core`)

From the two working samples (`users` with Express, Nest and CLI hosts, in-memory and Prisma adapters; `shop` with catalog, inventory and ordering). Layout per module: `src/modules/<name>/{domain,application,infrastructure,presentation,composition}` plus `<name>.public-api.ts`; `src/shared/` for the agreed shared kernel; `src/hosts/` for stack entry points. Each role has its own folder and suffix (`.entity .vo .rule .rejection .event .repository .use-case .command .query .port .mapper .adapter .fake .request .response .router .controller .nest-module .cli .composition .public-api .predicate .type .host`; `.spec` and `.contract` as extra tails).

Checkers, all run by one `check` script: typecheck; `dependency-cruiser` rules (`domain-is-pure`, `application-is-framework-free`, `core-uses-no-node-builtins`, `infrastructure-ignores-presentation`, `presentation-ignores-infrastructure`, `only-adapters-call-other-modules`, `other-modules-only-through-public-api`, `value-objects-ignore-entities`, `rules-stay-pure`, `shared-knows-no-module`), with `tsPreCompilationDeps: true` and `$1` capture groups; the file-name checker; tests; a run of the core alone with only TypeScript and the test runner installed. To add: `no-circular`, untested so far.

Settled house rules: results as data (`Result`, `accept`, `reject`, `isAccepted`, `isRejected`, a team convention, not a verdict in the Result-vs-exception debate); named predicates `isMissing`/`isPresent` in the core; value objects as branded types with smart constructors; immutable entities; abstract classes as ports; plain-class use cases with no decorators; composition functions; `useFactory` wiring for Nest; the repository interface in domain, technical ports in application; cross-module calls only from `infrastructure/adapters/*.adapter.ts`.

Not copied into skills: the sample's unsalted SHA-256 hasher (a placeholder, insecure).

## Documentation scheme (in the user's project)

Four kinds, following Diátaxis, one kind per file:

```
docs/architecture/
  overview.md         explanation: purpose, direction of dependencies, a Mermaid diagram
  concepts.md         explanation: why pieces compose (results, pure rules, ports) in plain words
  contract.md         reference: the versioned contract
  glossary.md         reference: domain language, owned by the domain agent
  how-to/             steps: add a rule, add a use case, add an adapter, swap a stack
  modules/<name>.md   generated facts plus one paragraph of purpose
  decisions/NNNN-*.md short decision records
```

Facts a tool can derive (module list, public APIs, ports, rules, rejections, dependency graph, file tree by suffix) are generated by a script, marked "generated, do not edit", and checked in CI. Reasons are written by hand. The always-loaded `AGENTS.md` stays about 30 lines and points into `docs/architecture/`. Reading order for a new agent: `AGENTS.md`, `overview.md`, the module's page, the code, then the checks. When documents and code disagree, the code and the checks win and the document is fixed.

## `arch-design`

Runs before code. Steps, each producing a file section:

1. Context: goals, non-goals, constraints.
2. Language and boundaries: walk the events and commands of the real story, build the glossary, split modules where the language changes. Few modules; one module is not one service.
3. Context map: which module calls which, through which port.
4. Composition check (the plain-word use of category theory): for each piece, what it takes in, what it returns, whether it can chain to the next, and where a result can be a rejection.
5. Risks: transactions, concurrency, crash between steps, uniqueness. Each risk gets a named handling or an accepted limit.
6. Alternatives and reasons, as decision records.
7. Work split: units sized for one agent and one layer, each with its done-command and the skill it uses.

Size tiers (from large-company practice): a small feature in an existing module gets steps 5 and 6 briefly; a new module gets all; a new system gets all plus ordering of modules.

Approval: the foreman approves, not the user, but only when all of these hold, each as a command with output: a skeleton of the proposed modules passes the dependency and file-name checks; every risk in step 5 has a handling or an accepted limit; every unit in step 7 has a runnable done-command. The foreman logs the approval and every architecture-level decision in `decisions.md` with `overrule?`; decisions worth keeping become decision records marked "proposed by foreman, awaiting review". The final report separates what the user approved at intake from what the foreman added. A change to an approved boundary mid-run is a finding that changes what the user would get, so it is already on the foreman's stop list.

## `foreman` change (small, last)

Add `arch-design` by name to intake and run-loop as a skill whose approval step the foreman performs under the rule above, and add a test in `test_skill_md.py`. No new stop-list entry.

## Limitations the skills must state

Taken from building the e-commerce sample:

- A crash between charging and saving the order leaves a charge with no order. Needs an outbox, a saga or an idempotency key. Not solved in the sample.
- Reserving stock concurrently is unsafe on a real database. Needs a conditional update or an optimistic version.
- There is no unit of work across the cart and order saves.
- `ordering` depends on the whole catalog module; narrow it to the needed methods.
- The shared kernel (money, product id) was admitted by the sample's author; the admission rule needs the owner's decision.
- Only in-memory adapters exist for the e-commerce modules; no Prisma, Mongo or Next test.
- No authentication; the customer id comes from the URL.
- `arch-sample`: the create-user use case parses the email twice; the contract suite sits in `domain/` and imports the test runner; there is no lint rule against `as Email` casts.
- No evidence yet that agents write better with these skills than without them.

## Testing

Per the official guide and the repo's improvement loop:

1. Before writing each skill, run an agent on a small task without the skill and note where it goes wrong. Write only rules for those gaps.
2. Scripts and templates are tested with pytest and vitest in the usual way (including the contract tests above and the checkers against planted violations, as done in the samples).
3. Each skill gets acceptance checks in `evals/acceptance.md` run by a fresh agent on at least two model sizes: add a business rule (domain), add a use case that calls another module (application), swap Express for the CLI host (presentation), swap in-memory for Prisma (infra). Pass means the sample's `check` script passes and no file in the domain or application changed for the two swap cases.
4. Fix, re-run, repeat until clean or the owner stops it.

## Build order (each item is its own small design, plan and commit series)

1. Foundation: the contract file, `contract-versions.json`, recorder, the dependency test, `impact.py`, the `AGENTS.md` rule.
2. `readable-code`.
3. `arch-core` template and checkers (from the samples).
4. `arch-domain`.
5. `arch-application`.
6. `arch-design`.
7. `arch-infra-in-memory`, `arch-infra-prisma`.
8. `arch-presentation-express`, then `nest`, `cli`, `next`.
9. The `foreman` change.

The first five are needed before any worker can build a module; items 6 to 9 each add a capability and can be reordered.

## Calls made after the builder check (the designer's, marked for review)

1. **Plan scope.** The first plan covers build item 1 (Foundation) only. Each later item gets its own design, plan and commit series when its turn comes.
2. **How a skill finds the contract.** `npx skills` installs one skill at a time, so `arch-core` is the only home of the contract. Every other skill says in its `SKILL.md` that it needs `arch-core` installed, and reads `docs/architecture/contract.md` in the user's project. `arch-core` ships a scaffold script with a versions file (the `part-slides` `scaffold.py` and `template-versions.json` pattern), which creates that file and brings an unchanged copy up to date. When the project's contract is older by a MAJOR version, the skill stops and says the project needs the upgrade first; it does not guess.
3. **Open decisions.** The samples' values are used and labelled provisional in the contract: immutable entities, results as data, the shared kernel limited to money and product id, a lint rule against `as` casts on branded types (added to the checkers), full strictness only in domain and application. Changing one later is a MAJOR bump of the contract and every dependent skill gets reviewed.
4. **Limitations.** Cheap fixes go into the shipped template and examples: parse the email once, move the contract suite out of `domain/`, narrow the `ordering` dependency on catalog to the methods it uses, add the cast lint rule, no hasher placeholder (the example takes a hasher port and its fake only). The three hard gaps (crash between charge and save, concurrent stock reservation, unit of work) are not implemented in the first version. They are stated as limitations, `arch-design` step 5 must name a handling or an accepted limit for each one that applies, and the e-commerce checkout is taught only as an example with its gaps listed, not as a pattern to copy.
5. **Acceptance runs.** pytest and vitest close each build item. The model-run acceptance checks run once after items 2 to 5 exist, then once per later item, through `foreman` with OpenCode: one cheaper worker model and one stronger model. They are run by the owner's request, not in CI, because they cost money. The Prisma swap check uses the `users` sample, which already has a Prisma adapter.
6. **Links that do not go through the contract.** The dependency record has two kinds of entry: a contract section, and a named heading or file of another skill (for example `foreman` relying on the output headings of `arch-design`, and `arch-design` naming the skill each work unit uses). The test fails when a named heading or skill no longer exists, and `impact.py` lists both kinds.

## Left to the builder

- Final skill names and category folder name.
- Exact wording of descriptions, tested for distinct selection.
- The format of `reviewed-against.json` and the hash scheme.
- Which sections of the contract each skill relies on.
- The generator for module pages (ts-morph or another tool; stdlib Python cannot read TypeScript, so a small Node script is likely).
- Whether the sample projects become fixtures under `arch-core` or stay outside the repo (copies now live in a folder outside the repo, without `node_modules`).

## Open decisions for the owner

- Immutable entities (used in the samples) or mutable.
- Result as data (used) or exceptions, as a stated team convention.
- The shared-kernel admission rule.
- A lint rule against unvalidated casts such as `as Email`.
- How strict the readability rules are outside domain and application.
