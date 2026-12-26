# Architecture contract

Contract version: 2.1.0

The rules of this project. `pnpm check` tests them as far as a tool can; Limits says what it does not see.

To go on with the project, this file and the code are enough: a new file looks like the nearest one of its kind. The skills explain what comes in for the first time.

## Layout

```
README.md                           what the system does, how to start it, a line for each module
architecture/
  stacks/<stack>.json               one registration file per connected stack
src/
  hosts/
    <stack>-<system>.host.ts        one function that opens the stores, builds the modules, says what follows from their events, and runs it all
  shared/                           words, result, identifier, events, together, jobs, outside, http, and what several modules share
  modules/
    module-map.json                 which module may use which, without circles
    <module>/
      <module>.public-api.ts        the only door: create<Module>(needs)
      domain/                       decides
      application/                  tells the steps, and says what the module needs
      infrastructure/<technology>/  does what the module needs
      presentation/
        http/                       what HTTP means for this module, for every HTTP stack
        <stack>/                    routes, controllers, pages or commands
  <folder>/                         a folder of a stack's own, such as `app/` and `features/` of Next.js: what people see
test/                               tests that run the whole program
```

A module without business rules has no `domain/`. `module-map.json` lists every module with the modules it may use, such as `{ "catalog": [], "ordering": ["catalog"] }`.

Inside a module, import with a relative path. Everywhere else use the short names from `tsconfig.json`: `#shared/…`, `#modules/…`, `#hosts/…`, and `#features/…` in a web app that has this folder.

## Where to look

| To find out | Open |
|---|---|
| what a module can do, for people and for jobs | `<module>.public-api.ts` |
| why something is refused, and every limit | the `.rule` that is named after the decision |
| what happens first, and what after it | the `.use-case`, and the `.step` that it goes on with |
| who may ask, and the status of a refusal | `presentation/http/<module>.http.ts` |
| what is found and saved together | the `.adapter` of the store |
| what follows in another module, and what runs by itself | `src/hosts/` |

A new request brings a rule, a use case, a line in the door and a row among the routes.

## File kinds

Every file ends with its kind, and a folder accepts only the kinds in this table. There are no folders inside `domain/` and `application/`.

| Folder | Kinds |
|---|---|
| `domain/` | `.entity` what a thing is, `.value` a checked value, `.rule` one decision and named after it, `.events` what has happened and others may hear of, `.examples` one thing in each of its statuses, for the tests |
| `application/` | `.use-case` the steps of one request, `.step` what two use cases do with a thing that is stored: the one of a request, and the one of the job that comes back to it, `.ports` what the module needs, `.view` what a caller sees |
| `infrastructure/<technology>/` | `.adapter`. The technology is `in-memory`, a connected stack, the module it calls, or `external` for a service outside the program |
| `presentation/http/` | `.http` the table of routes |
| `presentation/<stack>/` | the kinds in the stack's registration file |
| `<module>/` | `.public-api`, named after the module and the only file there |
| `src/hosts/` | `.host`, and `.modules` for what two hosts build in the same way |
| `src/shared/` | `.value` `.ports` `.adapters`, and the files `words`, `result`, `identifier`, `events`, `together`, `jobs`, `outside`, `http` and `<stack>-responses` |

`.spec` may follow any kind, and vitest may keep its `__snapshots__/` beside a test. Files ending in `.tsx`, stylesheets and images belong only in the folders of a stack.

## Rules

The core is `domain/` and `application/`, with two kinds of file from `src/shared/`: `.value`, which follows the rules of `domain/`, and `.ports`. Everything else follows the rules about imports and file names only.

| Where | Rule |
|---|---|
| `domain/` | Imports only itself and, from `src/shared/`, `words`, `result`, `identifier`, `.value` and `.ports` files. A `.value` file imports no entity. Decides and never waits: no `async`, no changed value, every field and list `readonly` |
| `application/` | Imports what the domain may import, `together` and `jobs` from `src/shared/`, the domain and its own files. Nothing here calls a use case |
| A use case, a step | One exported function: `(request, needs)` or, when nothing is asked, `(needs)` in a use case, and `(sale, needs)` in a step. Its types stand in the same file. No operator and no number: they belong in the domain. Its return type is written out, is a promise, and holds no domain type |
| A view | Plain data: no domain type and no `Date` |
| A port | What loads, saves or calls something returns a promise, so that a database or another server fits behind it. A clock and an id source answer at once. A store is named after its thing, `SaleStore`: the plural is the name of a door |
| The core | No class, and no value that is kept between two calls |
| The core | No `?` on a field or a parameter, except in a type named `…Request`. What may be missing is `\| null`, so nobody leaves it out without knowing |
| The core | No `throw`, clock, randomness, network, `process`, console or timer: ask for it through a port |
| The core | No `!`, `!==`, comparison with `null`, `undefined`, `true` or `false`, comparison inside `not(...)`, `in`, `? :`, `??`, `?.`, mixed `&&` and `\|\|`, unnamed compound `if`, counting loop, or true/false parameter |
| The core | Whole words in names, no import renamed with `as`, and an export only where the thing is written. At most 3 parameters and 2 levels of nesting |
| The core | A comment gives a reason and starts with `Why:`. A port may say in a `/** … */` comment what it guarantees. No comment switches a rule off |
| The core | Only the file that declares a type casts to it |
| The core | What only its own file uses is not exported, what only one use case does is no step, and nothing stays that only a test uses. No function stands twice in a module: a question that two rules ask stands in the file of the thing |
| Other modules | Only `infrastructure/` calls another module: by type, through its door, and only when `module-map.json` allows it. The `.public-api.spec` of a module builds the ones that it uses for real, as a host does |
| Two modules, one change | What belongs together is stored in one transaction, or nothing of it: `together` when the other module can refuse, an event for what follows. Neither calls anything outside of the program |
| `presentation/` | Enters by the door of its own module |
| `src/hosts/` | Builds modules through their doors, and never imports the core of a module |
| Everywhere | Modules and shared files know no host, shared files know no module, imports make no circle, and what comes from one file is one import |

## Results and words

- An expected refusal is data: `accept(value)` or `reject("reason", details)`, checked with `isAccepted` and `isRejected`. Something broken is thrown, and only outside the core.
- Conditions are words: `isMissing`, `isPresent`, `isBlank`, `isEmpty`, `not`. Moments are compared as they are, `now >= sale.endsAt`, and moved with `timeAfter` and `timeBefore`.
- `Identifier<"Customer">` is the type of an identifier. A plain text is one, `const id: CustomerId = "c-1"`, so there is no cast, no check and no function that makes one. Only the identifier of another kind does not compile.
- An event says what happened, under a name of its own, and the module that hears it decides what follows. It is told once, in the transaction of the change, and nobody can refuse it. When something else happens that has the same effect there, it is a new kind of event, and never the old one with other values.
- A module gives out plain data from `.view.ts` files, never a domain type. Plain data is what JSON can carry, so that the same door works over HTTP: a moment leaves as ISO text.

## Tests

Each thing is tested once, in the lowest place where it can go wrong:

| What | Where |
|---|---|
| a rule: what it refuses, its limits, what it changes | the `.spec` beside its file in `domain/` |
| the steps: many requests at once, a breakdown halfway, a job, an event | `<module>.public-api.spec.ts`, on the store that the program uses |
| a query: each of its conditions, its order, nothing found | the `.spec` of its adapter, where a row stands for each condition that fails only that one |
| a route: one accepted request, and who may not ask | the program as it runs, in `test/` |

The spec of a rule is a table that can be held against the task: when, and what comes out. Every change brings its tests, and they stay; `pnpm check` reports a `.rule` without a `.spec`. At the end of a change, `pnpm faults HEAD` plants one fault after another in the changed lines and names those that no test notices; when the change is committed already, give it the commit before. What a lower place shows is not asked again in a higher one. Only a service outside the program is replaced, by one stand-in for all tests. The status of a refusal stands in the route table.

## Stacks

A stack connects by adding files: its registration, `src/shared/<stack>-responses.ts`, `presentation/<stack>/` in each module, and `src/hosts/<stack>-<system>.host.ts`. Its packages come in with `pnpm add`. No existing file changes, apart from what `pnpm add` and `pnpm pkg set` write and, for a database, the host that opens it.

`architecture/stacks/<stack>.json`:

| Field | Meaning |
|---|---|
| `skill` | the skill that teaches this stack, or the project's own document about it |
| `layer` | `presentation` or `infrastructure` |
| `packages` | npm packages that only this stack's folders may import; a host may also open a database package |
| `kinds` | the file kinds of `<layer>/<stack>/` |
| `ownFolders` | optional: the stack's own folders under `src/`, each with the names of its code files; `src` itself for files that the framework wants there |
| `order` | optional: some of these folders, in the order in which imports go. Each uses itself and those after it, never one before it |
| `apart` | optional: those of these folders whose own folders do not import each other |
| `lint` | optional: a file with ESLint settings for the files of the stack |
| `checks` | optional: commands that `pnpm check` runs first |

Nothing outside a stack relies on its files, and its own folders show or connect: they import the stack's own hosts, its presentation and shared files.

## HTTP

Every HTTP stack gives the same answers. `presentation/http/<module>.http.ts` holds a table of the module's routes, so a reader sees in one place who may ask, where each field comes from, and what is refused with which status:

```typescript
import { fromBody, fromPath, fromQuery, fromSignIn, number, optional, text, type RoutesOf } from "#shared/http";
import type { Tickets } from "../../tickets.public-api";

export const ticketsRoutes = {
  buySeat: {
    route: "POST /sales",
    takes: { buyerId: fromSignIn, showId: fromBody(text), seat: fromBody(number), note: fromBody(optional(text)) },
    refuses: { "show-is-unknown": 404, "seat-is-taken": 409, "seat-is-invalid": 422 },
  },
  showSale: {
    route: "GET /sales/:saleId",
    takes: { buyerId: fromSignIn, saleId: fromPath },
    refuses: { "sale-is-unknown": 404 },
  },
  listShows: {
    route: "GET /shows",
    openTo: "everyone",
    takes: { mostSatang: fromQuery(number) },
    refuses: { "price-is-invalid": 422 },
  },
} satisfies RoutesOf<Tickets>;
```

- **Key:** a function of the module's door. A function without a route cannot be reached over HTTP.
- **`takes`:** one source for each field of the request, with the same name on both sides, or `"nothing"` for a function without a request. Who asks comes from the sign-in only.
- **`refuses`:** a status from 400 to 499 for every rejection. A new rejection without a status does not compile. `"nothing"` is for a function that gives no `Result`, and `{}` for one whose `Result` never refuses.
- **`openTo`:** without it, a route needs a sign-in and tells the function who asks. `"everyone"` needs no sign-in, and `"everyone who is signed in"` does not tell the function who asks.

A reader never refuses. It gives a value that the domain has to refuse:

| Reader | Gives | For what does not fit |
|---|---|---|
| `text` | the text | `""` |
| `number` | the number, in an address also from its text | `NaN` |
| `yesOrNo` | `true` only for true | `false`, so no must be the safe answer |
| `optional(…)` | nothing when the field is missing; every field with a `?` needs it | what the inner reader gives |
| `orNone(…)` | `null`, where it has a meaning such as "no limit" | what the inner reader gives |
| `listOf(…)` | a list, in an address also from one value | a list with one unreadable item |
| `fields({ … })` | an object with exactly these fields | every field unreadable |

A field from the path is always text. A field that has one of a few texts is a `string` in the request, and the domain says which ones are right.

What a table cannot say, such as a cookie, a file or a request of another shape, is an ordinary route of the stack. Its statuses stand in the same file as `StatusByReason`, and it reads bodies with `fieldsOf`, `textFrom` and `numberFrom`.

The code of a stack makes routes with `requestFrom` and `answerTo`, and does not start when `faultsOf` finds something.

| Request | Answer |
|---|---|
| accepted, from a route table | 201 for `POST`, 200 for the others, 204 when there is nothing to say |
| refused | the status from the table, with `reason` and its details |
| not signed in | 401, `not-signed-in` |
| a body that is not JSON | 400, `body-is-not-json` |
| something broke | 500, `something-broke`, and nothing about the cause |

## Limits

`pnpm check` reads names, imports and syntax, not meaning. It does not see a shortened word in a name, a use case in the wrong module, a local list or a constant that is changed (`push`, `sort`, `set`), a type alias or `any` that hides a domain type, an entity returned where its view is expected (it leaves with all its fields), or a type guard that takes the place of a cast.

How two requests for the last piece, or a crash between charging and saving, are handled: see the skill `arch-application`.
