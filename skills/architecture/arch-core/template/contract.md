# Architecture contract

Contract version: 0.1.0

The rules every architecture skill relies on. A change here changes what the skills teach: bump the version (MAJOR for a breaking change of layout, suffix list or dependency rule; MINOR for an addition), run `python3 skills/architecture/scripts/record_contract_versions.py`, then review every skill that `python3 skills/architecture/scripts/impact.py contract` lists.

## Layout

Per module: `src/modules/<name>/{domain,application,infrastructure,presentation,composition}` plus `<name>.public-api.ts`. Shared kernel in `src/shared/`. Stack entry points in `src/hosts/`.

## File suffixes

Each role has its own folder and one suffix: `.entity .vo .rule .rejection .event .repository .use-case .command .query .port .mapper .adapter .fake .request .response .router .controller .nest-module .cli .composition .public-api .predicate .type .host`. `.spec` and `.contract` are allowed as extra tails.

## Dependency rules

Domain is pure. Application is framework-free. Core uses no Node built-ins. Infrastructure and presentation do not import each other. Only `infrastructure/adapters/*.adapter.ts` call other modules, and only through their `*.public-api.ts`. Value objects do not import entities. Rules stay pure. Shared knows no module.

## Results and predicates

Results are data: `Result`, `accept`, `reject`, `isAccepted`, `isRejected`. In the core, named predicates (`isMissing`, `isPresent`) replace `!`, `=== null` and ternaries.

## Provisional decisions

Provisional in 0.1.0; changing one is a MAJOR bump: immutable entities; results as data (a team convention, not a verdict in the Result-versus-exception debate); the shared kernel limited to money and product id; a lint rule against `as` casts on branded types; full readability strictness only in domain and application.

## Limits

Not solved by this contract: a crash between charging and saving, concurrent stock reservation, a unit of work across aggregates. Skills state these as limits.
