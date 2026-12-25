# Design: architecture contract 1.0, with one skill per stack

- Date: 2026-12-25
- Status: Approved by the owner on 2026-12-25. `arch-core` and `readable-code` are built (item 1 of the build order); the rest is not. What changed after the approval is listed under "Changes made while planning" and "Changes made while building".
- Size: several projects, built one at a time (see Build order). The first plan covers `arch-core` and `readable-code` only.
- Replaces, in `2026-12-06-architecture-skill-family-design.md`: the layout of the project template, the settled house rules, the names of the presentation and infrastructure skills, and the build order. The rest of that document still holds, including `arch-design`, the documentation scheme and the `foreman` change.

## Intent

The owner wants a modular clean architecture whose code is easy to follow, taught by skills that can each be edited alone. Every stack that connects to a system gets its own skill: Express, NestJS and Next.js now, others later. Adding or removing a stack must not touch the business code, another stack, or another stack's skill.

## Goals

1. A reader opens few files to understand one use case.
2. A stack connects by adding files. The only existing files that change are the ones `pnpm add` writes and, for a database, the host that opens it.
3. A stack skill needs `arch-core` and no other skill.
4. Every HTTP stack gives the same answer to the same request, and one shared suite proves it.
5. A rule that a tool can check is checked by a tool. The skills teach judgement and show one example.

## Non-goals

- Solving a crash between charging and saving, concurrent stock reservation, or a unit of work. `arch-application` handles these in its own design.
- Sign-in and permissions. The sample takes the customer id from the URL.
- Languages other than TypeScript.
- Moving the owner's existing samples to the new layout.

## Anti-goals (a failure even when every check passes)

- A stack skill that needs another stack skill.
- The same HTTP rule written in more than one skill.
- A checker that passes because it read nothing. Every rule has a planted fault in the tests.
- House taste presented as research.

## Approaches considered

**Layout**

| Option | Trade-off |
|---|---|
| A. Keep 0.1.0 and only add checkers | The smallest change, but understanding `checkout` still takes 21 files |
| **B. Layers on the outside, files by subject inside a layer, outer layers by technology** (picked by the owner) | Few files to open and stacks are easy to swap, at the cost of a MAJOR contract change |
| C. One folder per feature, with all layers inside | Everything about a feature sits together, but every feature folder then holds stack code: swapping a stack touches them all, and one agent per layer no longer works |

**How stacks become skills**

| Option | Trade-off |
|---|---|
| **One skill per stack, with the shared HTTP rules in `arch-core`** (the owner's direction) | An edit touches one skill, and a project loads only what it uses. A contract change needs a review of each skill, which the repo's test already enforces |
| One presentation skill with a reference file per stack | The shared text has one home, but every edit touches the skill that all stacks use |
| Stack skills that also carry the HTTP rules | Nothing is shared, but the status table and the shared suite exist three times and drift apart |

**How the checkers learn about a stack**

| Option | Trade-off |
|---|---|
| **One registration file per stack, read by the checkers** (chosen) | One more file format to keep stable |
| Each stack skill edits the shared checker config | Two skills edit one file, and `scaffold.py` stops updating a file the project has changed |
| `arch-core` knows every stack in advance | Every new stack is a contract change, and every skill must be reviewed for it |

## What changes from contract 0.1.0

† marks a change that reverses a decision the owner made earlier.

| What | 0.1.0 | 1.0 | Why |
|---|---|---|---|
| Folders in `domain/` and `application/` † | one per kind | none; the suffix still says the kind | 56 of the 94 production files in the old sample had 9 lines or fewer |
| Folders in the outer layers † | one per kind | one per technology | a stack can be added or deleted as a folder |
| Repository interfaces † | in `domain/` | in `application/<module>.ports.ts`, with everything else the module needs | the domain never loads anything |
| Ports † | abstract classes | plain types | NestJS needed classes as tokens; it now receives only the finished module |
| Use cases † | classes | functions `(request, needs)`, with the request type and the rejections in the same file | one file tells the whole story |
| Module entry | `composition/` and `<module>.public-api.ts` | one door, `<module>.public-api.ts`, with `create<Module>(needs)` | hosts, stacks and other modules enter the same way |
| What leaves a module | not decided | plain data from `.view.ts` files, never an entity | the same door also works over HTTP |
| Value object suffix | `.vo` | `.value` | `vo` is itself an abbreviation |
| Comments in the core | none | `// Why: …`, and `/** … */` on a port | a reason cannot be turned into a name |
| Which module may use which | not declared | `module-map.json`, without circles | the graph is decided before the code |
| Readability check | regular expressions, run by hand | ESLint, part of `pnpm check` | the current checkers caught 0 of 16 planted faults |

Unchanged: immutable entities, refusals as data (`Result`, `accept`, `reject`), named predicates, the dependency direction, and `domain` and `application` as separate skills.

## Layout

```
architecture/stacks/<stack>.json      one registration file per stack
src/
  hosts/
    shop.modules.ts                   opens the stores and builds the modules
    <stack>-shop.host.ts              puts the modules on one stack
  shared/                             words, result, identifier, http, *.value, shared.ports, <stack>-responses
  modules/
    module-map.json                   which module may use which
    ordering/
      ordering.public-api.ts          the only door
      domain/                         decides: cart.entity.ts, order.entity.ts
      application/                    tells the steps: checkout.use-case.ts, ordering.ports.ts, order.view.ts
      infrastructure/<technology>/    in-memory/, sqlite/, and catalog/ for calls to that module
      presentation/
        http/                         what HTTP means for this module, shared by every HTTP stack
        <stack>/                      express/, nestjs/, nextjs/, cli/
  app/                                only with Next.js, which owns this folder
```

A module without business rules has no `domain/`.

| Folder | File kinds |
|---|---|
| `domain/` | `.entity` `.value` `.rule` `.events` |
| `application/` | `.use-case` `.ports` `.view` |
| `infrastructure/<technology>/` | `.adapter`; the technology is `in-memory`, a registered stack, or the name of another module |
| `infrastructure/` | `.contract`, the tests every store must pass, as a function that the `.adapter.spec.ts` of each technology calls |
| `presentation/http/` | `.http` `.client` |
| `presentation/<stack>/` | the kinds its registration file lists |
| `src/hosts/` | `.modules` `.host` |
| `src/shared/` | `.value` `.ports` `.adapters`, and the files `words`, `result`, `identifier`, `http` and `<stack>-responses` |

`.spec` may follow any kind. Files ending in `.tsx`, stylesheets and images belong only in the folders of a stack.

## Rules, and the tool that checks each

| Rule | Where | Checked by |
|---|---|---|
| Domain imports only domain and the plain shared files; application adds its own ports | core | dependency-cruiser |
| A use case does not call another use case | `.use-case.ts` | dependency-cruiser |
| Only `infrastructure/` calls another module, by type, through its door, and only when `module-map.json` allows it | modules | dependency-cruiser |
| Modules and shared files know no host; no import circles | everywhere | dependency-cruiser |
| Every file ends with its kind and sits in a folder that accepts it | `src/` | `check-file-names.mjs` |
| No `!`, `!==`, comparison with `null`, `undefined`, `true` or `false`, `? :`, `??`, `?.`, mixed `&&` and `\|\|`, unnamed compound `if`, counting loop, or true/false parameter | core | ESLint |
| No `throw`, clock, randomness, network, `process` or timer | core | ESLint |
| No class, `async`, changed value, or field that is not `readonly` | domain | ESLint |
| No operator and no number; the return type is written out and names no domain type | use cases | ESLint |
| A type is cast only in the file that declares it | core | ESLint |
| Whole words in names, with a list of forbidden short forms; at most 3 parameters | core | ESLint with cspell |
| A comment starts with `Why:`; a port may carry a `/** … */` promise | core | ESLint |
| No comment switches a rule off | core | ESLint |
| Every import that starts with `#` or `.` is found | everywhere | dependency-cruiser |

"Core" is `domain/` and `application/`. The outer layers follow the import and file-name rules only, because a framework often decides how code looks there.

## How a stack connects

A stack skill adds these files and edits none:

1. `architecture/stacks/<stack>.json`: the registration.
2. `src/shared/<stack>-responses.ts`: turns a result into the stack's answer, and answers a bad body and a broken system.
3. `src/modules/<module>/presentation/<stack>/`: the routes, controllers or pages of each module.
4. `src/hosts/<stack>-<system>.host.ts`: puts the modules on the stack.
5. Config files that only this stack reads, such as `next.config.ts`.

Its packages come in with `pnpm add`. When a package has an install script, pnpm notes it in `pnpm-workspace.yaml` and leaves the script off.

### The registration file

```json
{
  "skill": "arch-nextjs",
  "layer": "presentation",
  "packages": ["next", "react", "react-dom"],
  "kinds": ["handlers", "page", "component"],
  "ownFolders": { "src/app": ["page", "layout", "route", "loading", "error", "not-found", "action"] }
}
```

| Field | Meaning |
|---|---|
| `skill` | named in the checker's message, so an agent knows which skill to load |
| `layer` | `presentation` or `infrastructure`, so databases register the same way |
| `packages` | npm packages that only this stack's folders may import |
| `kinds` | file kinds allowed in `<layer>/<stack>/` |
| `ownFolders` | folders the framework insists on, and the file names allowed there |

The checkers turn each file into three rules: nothing outside the stack relies on its files; its packages stay in its folders (a database package may also be opened in a host); and its own folders only connect, so `src/app/` imports a host and the module's `presentation/nextjs/`, never a use case or an adapter. A folder that no file registers is an error.

### What the HTTP stacks share

- `presentation/http/<module>.http.ts` holds the HTTP status of every rejection and reads request bodies. The table is a `Record<Rejection, number>`, so a new rejection without a status does not compile.
- `presentation/http/<module>.client.ts` is the same door over HTTP (see Next.js below).
- `src/shared/http.ts` holds the words both need.
- One suite of HTTP stories, `test/<system>-over-http.scenarios.ts`, runs against the real server of every stack. It includes an empty body (422), a body that is not JSON (400) and a broken system (500, saying nothing about the cause).

### The host

`openShopStores()` opens what must outlive a request, and `createShopModules({ stores })` builds the modules from it. They are separate functions because Next.js needs to keep the first and rebuild the second.

## What each stack skill must teach

Each row was seen in the spike with Express 5.3.0, NestJS 12.7.6 and Next.js 16.5.3 on Node 26.13.1. Check them again when a framework changes its MAJOR version.

| Stack | Rule | Without it |
|---|---|---|
| Express | End the app with the failure handler | unless `NODE_ENV` is `production`, the caller received the error message, with a secret in it, and the stack trace |
| NestJS | Its container holds only the finished module, under a symbol; no decorator enters the core | a use case would import NestJS, which the checker reports |
| Next.js | Keep the opened stores on `globalThis` | pages and API routes had separate stores: an order made through the API gave 404 as a page |
| Next.js | Keep the stores only, not the modules | in `next dev`, a changed business rule had no effect |
| Next.js | Open the stores inside a function | the host ran 5 times during `next build` |
| Next.js | Start the host with `import "server-only"` | a browser component could import the host, and the build passed |
| Next.js | Put a server action in `src/app/`, beside its page | an action cannot be handed its needs, so it must ask the host, which a module may not do |
| Next.js | Wrap every route handler | an empty body and a body that is not JSON both gave 500 |
| Next.js | Give it a `tsconfig` that includes only `src/app/` | a type error in an unrelated test failed `next build` |

`globalThis` lasts as long as one process. A deployment with several processes needs a real database, as it does with any stack.

Express and NestJS need a build step: plain `node` could not run the sources, because imports carry no file extension. One esbuild bundle worked for both, NestJS decorators included.

### Next.js inside the system, or in front of an API

One skill covers both. The door takes and returns plain data, so `orderingOverHttp(address)` has the same type as `createOrdering(needs)`, and the host picks one. In the spike the pages, the form's action, the use cases and the domain were the same files in both arrangements; the second ran in front of a NestJS server.

## The skills

| Skill | Owns |
|---|---|
| `arch-core` | the contract, the template, the checkers, `scaffold.py`, the shared HTTP rules |
| `readable-code` | how names and conditions are written, for what ESLint cannot judge |
| `arch-domain` | `domain/` |
| `arch-application` | `application/`, the door, `module-map.json`, calls to another module |
| `arch-express`, `arch-nestjs`, `arch-nextjs`, later `arch-cli` | `presentation/<stack>/`, the stack's host, its own folders |
| `arch-<database>` | `infrastructure/<database>/`, and its run of the store tests |

Every skill needs `arch-core` and nothing else. Each description names the folders the skill owns, so an agent picks a skill by where it is working.

A stack skill installs its files with `arch-core`'s script: `python3 <arch-core>/scripts/scaffold.py <project> --from <skill>`. The script uses the stack's own `template/` and `template-versions.json`, and stops when the project's contract has another MAJOR version than the skill's `reviewed-against.json`.

## Evidence, and its limits

A throwaway spike rewrote the shop sample (catalog, inventory, ordering) and connected every stack to it.

| Question | Result |
|---|---|
| Can each stack stand alone? | With the files and packages of the others deleted, all five checks passed for Express, NestJS, Next.js and the command line |
| Does a new stack change existing files? | NestJS added 10 files and Next.js 21, tests included; neither changed one (packages aside) |
| Do the stacks answer alike? | The same 7 stories pass on all three, over real servers |
| Do the checkers find faults? | 48 of 48 planted faults caught, 7 of 7 valid cases passed |
| How much code is a stack? | Core 515 lines, adapters 159, shared HTTP 70; Express 83, NestJS 108, Next.js 184 with two pages and a form |
| What does a reader open for `checkout`? | 21 files and 12,693 characters before; 6 files and 9,046 characters now |
| And for the small `get-order`? | 9 files and 4,113 characters before; 5 files and **6,939** characters now, which is worse |
| Does the repo notice a contract change? | With three pretend stack skills in a scratch copy, the existing check named every skill to review |

Limits:

- One small sample. The same author wrote the code, the rules and the faults, so 48 of 48 shows that tools can check these rules, not that they find every mistake.
- No agent has worked from these skills yet, and nobody measured how well people understand the code.
- Stores were in memory or SQLite, in one process.
- The import checker of the spike could not find the two imports that reach a `.tsx` file by its short name, so no rule was applied to them. This was found while planning; with the fix below, both obey the rules.
- No experiment supports Clean Architecture itself. It is house style, and the skills say so.

## Testing

1. Before a skill is written, an agent does a small task without it. The skill covers the gaps that were seen.
2. In pytest, each stack's template is put on the core template in a temporary folder. `pnpm check` must pass there, the HTTP stories must pass against the stack's real server, and every planted fault must fail with the right rule.
3. Everything 0.1.0 catches stays in the tests: the six faults of its acceptance list, and the 11 forms `check_readable.py` reports. In the spike ESLint caught all 11. The first version of the new checkers missed one of the six, a cast such as `text as CustomerId`, so compare again after any change to the rules.
4. Neither version catches `typeof order === "undefined"` yet. Add it.
5. After a skill is written, a fresh agent builds a module with it. This run and the one in item 1 cost money, so each needs the owner's go-ahead.

## Moving `arch-core` and `readable-code` to 1.0

One pull request, because the review test fails until both skills are done:

1. Write contract 1.0.0 and record it with `record_contract_versions.py`.
2. Replace the template: checkers, `eslint.config.mjs`, `cspell.json`, shared files, `module-map.json`, an empty `architecture/stacks/`. Record it with `record_template_versions.py`.
3. Remove `check-casts.mjs` and `check_readable.py`; ESLint covers both.
4. Teach `scaffold.py` the `--from` option.
5. Review both skills, then update each `reviewed-against.json`.

A project on 0.1.0 is safe: `scaffold.py` already refuses another MAJOR version until it is run with `--upgrade-major`.

## Build order

Each item gets its own plan and commits.

1. `arch-core` and `readable-code`, moved to contract 1.0.
2. `arch-domain`.
3. `arch-application`, with its own design for the gaps listed under Non-goals.
4. `arch-express`: the smallest stack, so it proves the connection.
5. `arch-nestjs`.
6. `arch-nextjs`: the stack with the most rules of its own.
7. The first database skill, for the database the owner uses.
8. `arch-design`, then the `foreman` change.

Items 4 to 6 can swap places.

## Calls made by the designer, for the owner to check

1. Stack skills are named `arch-express`, not `arch-presentation-express`: shorter, and equal to the folder name.
2. The shared HTTP rules live in `arch-core`, not in an `arch-http` skill, so a stack skill needs one other skill instead of two. A project with only a command line gets one unused file.
3. `experimentalDecorators` and `jsx` are on in the core's `tsconfig.json`. They do nothing without decorators or JSX, and no stack has to edit that file.
4. ESLint, typescript-eslint and cspell become development dependencies of every project.
5. `check_readable.py` is removed rather than kept beside ESLint.

## Changes made while planning

A trial of the new template showed these points. None reverses a decision above.

| Change | Why |
|---|---|
| The short names `#shared/…`, `#modules/…` and `#hosts/…` are declared in `tsconfig.json`, not in `package.json` | vitest and dependency-cruiser did not find `.tsx` files through `package.json`; with `tsconfig.json`, every tool did, Next.js and esbuild included |
| An import that is not found is an error | the checker used to pass over it in silence |
| `.contract` files hold a function, and each store calls it from its own test | with one shared test file, a new database had to edit it |
| No comment can switch a rule off in the core | `/* eslint-disable */` hid every fault below it |
| `.tsx`, stylesheets and images belong only in the folders of a stack | ESLint did not read a `.tsx` file in `domain/`, and a stylesheet in a stack's folder was reported as misnamed |
| `architecture/words.txt` holds the project's business words | in `cspell.json` they would stop `scaffold.py` from updating that file |
| `pnpm-workspace.yaml` sets `strictDepBuilds: false` | pnpm 12 ended with an error when a package such as esbuild has an install script, so every stack would have to edit that file |
| `scaffold.py` lists `retired` files and what the project's own `package.json` lacks | a project moved from 0.1.0 could keep a `check` script that never runs ESLint |
| A project needs Node.js 22.18 or later | the new checkers need it |

## Changes made while building

None reverses a decision above either.

| Change | Why |
|---|---|
| A comparison inside `not(...)` is reported in the core | an agent without the skill wrote `not(booking.status === "confirmed")`, which got past the rule against `!==` |
| Plain data is what JSON can carry, so a moment leaves a module as ISO text | the same door has to work over HTTP |
| A use case returns a promise, and so does a port that loads, saves or calls something | an agent wrote both without promises, because its store was in memory; no database driver that answers later and no HTTP client fits such a door |
| No import in the core is renamed with `as` | two agents gave a rule and a use case the same name |
| The rule that `presentation/` enters by the door looks at imports of `src/` only | it also reported `node:crypto` and packages such as `server-only` |
| `vitest` leaves hidden folders out | a skill installed in the project's `.claude/skills/` brought its own tests, and `pnpm check` ran them |
| A type alias in the use case's file can still hide a domain type from the check of the return type | following aliases would also report a rejection that a rule in `domain/` owns; the skill lists it as a limit |

A review of the finished branch led to these:

| Change | Why |
|---|---|
| A class, and a value kept between two calls, are reported in the whole core; a use-case file exports one function and its types | code in the shape of contract 0.1.0 passed the checks once its files were moved |
| The `.value` and `.ports` files in `src/shared/` follow the rules of the core, and the core may import every `.ports` file there | a shared value could throw, read a file or be a class, and nothing said so; `names` accepted a second ports file that `arch` refused |
| A view holds no domain type and no `Date`, and a list in the domain is `readonly` | the contract said so, and no checker looked |
| A `.value` file imports no entity | contract 0.1.0 has this rule, and the table of changes above left it out by mistake |
| Another document at `docs/architecture/contract.md` stops `scaffold.py` | it was overwritten |
| The report says what a kept `package.json` lacks and which scripts it wrote differently, as two lists; the upgrade steps start with the checkers the project had changed | one list told the reader to copy over scripts that the project had extended; an old copy of the import rules let forbidden imports pass |

## Left to the builder

- The wording of the skills, descriptions and checker messages.
- Closing the stores when a host stops, which the spike did not try.
- The build and start commands of `arch-express` and `arch-nestjs`.

## Key code from the spike

The spike lives in a temporary folder, so the parts that are hard to guess are kept here.

A use case:

```ts
export async function checkout(
  request: CheckoutRequest,
  { carts, orders, prices, stock, payments, clock, ids, events }: OrderingNeeds,
): Promise<Result<OrderView, CheckoutRejection>> {
  const customerId = identifierFrom<"Customer">(request.customerId);
  if (isMissing(customerId)) return reject("customer-id-is-invalid");

  const cart = await carts.cartOf(customerId);
  const unitPrices = await prices.findFor(productsIn(cart));
  if (isRejected(unitPrices)) return unitPrices;

  const placement = placeOrder({ id: ids.next(), cart, unitPrices: unitPrices.value, placedAt: clock.now() });
  if (isRejected(placement)) return placement;
  const order = placement.value;

  const reservation = await stock.reserve(order.lines);
  if (isRejected(reservation)) return reservation;

  const charge = await payments.charge({ orderId: order.id, amount: order.total });
  if (isRejected(charge)) {
    await stock.release(order.lines);
    return charge;
  }

  const { reference } = charge.value;
  const paidOrder = markAsPaid(order, reference);
  await orders.save(paidOrder);
  await carts.save(emptyCartFor(customerId));
  await events.publish([orderPlaced(order), orderPaid(order, reference, clock.now())]);
  return accept(viewOrder(paidOrder));
}
```

It shows the style, not a safe payment: a crash after `charge` leaves a charge without an order.

The Next.js host:

```ts
import "server-only";

// Why: Next.js loads this file once for pages and once for API routes, and again on every edit; globalThis keeps one set of stores.
const keptByTheProcess = globalThis as { shopStores?: ShopStores };

// Why: a function, so that `next build` can load the routes without opening a database.
function shopModules() {
  keptByTheProcess.shopStores ??= openShopStores();
  return createShopModules({ stores: keptByTheProcess.shopStores });
}

export function ordering(): Ordering {
  const api = process.env.SHOP_API;
  if (api) return orderingOverHttp(api);
  return shopModules().ordering;
}
```

The rules that `.dependency-cruiser.cjs` makes from the registration files:

```js
const stackRules = stacks.flatMap(({ name, skill, layer, packages, ownFolders }) => {
  const folders = Object.keys(ownFolders);
  const home = [`^src/modules/[^/]+/${layer}/${name}/`, `^src/hosts/${name}-`, `^src/shared/${name}-responses\\.ts$`, ...folders.map((folder) => `^${folder}/`)];
  const mayUse = layer === "infrastructure" ? [...home, "^src/hosts/"] : home;
  const comment = `The skill ${skill} says how to do this.`;
  const rules = [{ name: `nothing-else-relies-on-${name}`, comment, severity: "error", from: { path: "^src/", pathNot: [...mayUse, TESTS] }, to: { path: home } }];
  if (packages.length > 0) rules.push({
    name: `${name}-packages-stay-in-its-folders`, comment, severity: "error",
    from: { path: "^src/", pathNot: [...mayUse, TESTS] }, to: { path: packages.map((one) => (one.startsWith("node:") ? `^(${one}|${one.slice(5)})$` : `node_modules/(@types/)?${one}/`)) } });
  if (folders.length > 0) rules.push({
    name: `${name}-folders-only-connect`, comment, severity: "error",
    from: { path: folders.map((folder) => `^${folder}/`) }, to: { path: "^src/", pathNot: [...home, "^src/shared/"] } });
  return rules;
});
```

`dependency-cruiser` prints the `comment` only with `--output-type err-long`.
