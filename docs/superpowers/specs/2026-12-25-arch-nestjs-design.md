# Design: `arch-nestjs` and contract 1.1

- Date: 2026-12-25
- Status: approved by the owner on 2026-12-25
- Size: an addition to the contract (own pull request), one stack skill with a template, one short addition to `arch-application`. Second of `arch-prisma`, `arch-nestjs`, `arch-nextjs`.
- Needs first: the fix of the rule about a stack's packages in `arch-core` (pull request #77).

## Why

The owner builds modular systems whose business code reads like plain language and does not change when a stack does. NestJS is used a lot, and its code should be as easy to read as possible, because that makes review easy. NestJS normally builds the use cases itself, through decorators and its container. That ties the core to NestJS, and Next.js could not use the same modules.

## Goals

- `domain/` and `application/` do not change when NestJS is added or removed.
- A reviewer sees in one place, for each route: who may call it, where each value comes from, and what it refuses with which status.
- A mistake in a route stops the compiler or the start of the server, as far as a tool can see it.
- Refused, unreadable, broken and not signed-in requests get the answers that the contract gives for every HTTP stack.
- The server stops without cutting off a request, a job or the database.
- Work that may happen later goes by event, without the modules knowing each other.

## Not goals

- A sign-in system, sessions, or roles. The skill shows where they connect.
- Kafka, RabbitMQ, microservices, WebSockets, GraphQL, Swagger, `@nestjs/outbox`, `@nestjs/workflows`.
- A client made from the route table. It was tried and works; it belongs to `arch-nextjs`.
- Choosing cryptography. That becomes a skill of its own for all stacks, after this one, with its own design. Section 7 has the two rules that NestJS needs until then.
- Converting an existing NestJS project.

## Approaches

How the modules reach NestJS:

| | How | Trade-off | |
|---|---|---|---|
| A | `<system>.modules.ts` builds the modules, NestJS receives them finished | The container serves only the HTTP layer | **chosen by the owner** |
| B | NestJS builds the use cases with `useFactory` | Next.js needs the wiring a second time | no |
| C | `@Injectable()` on the use cases | The core imports NestJS, which the contract forbids | no |

How a route is written. The same module with 5 routes, and the same 13 mistakes planted one at a time. Tests are not counted, and the mistakes and rules are ours, so the numbers compare the four styles and nothing else.

| Style | Only a person can see | Lines | |
|---|---|---|---|
| As the NestJS documentation writes it | 8 | 68 | no |
| A controller with `valueOrRefusal` (first draft) | 8 | 45 | no |
| A route table, and a class with `@Endpoint(route)` | 2 | 57 | no: each method only passes its request on |
| **The route table only** | 1 (a wrong status number) | 31 | **chosen by the owner** |

What the table costs: it does not look like the NestJS documentation, about 125 lines of shared code have to be known, and Swagger would not know the fields of a body.

## Contract 1.1: the route table

`presentation/http/<module>.http.ts` holds the table. It imports no framework, so Next.js and others can use it.

```typescript
export const ticketsRoutes = {
  buySeat: {
    route: "POST /sales",
    takes: { buyerId: fromSignIn, showId: fromBody(text), seat: fromBody(number) },
    refuses: { "show-is-unknown": 404, "seat-is-taken": 409, "seat-is-invalid": 422 },
  },
  listShows: {
    route: "GET /shows",
    openTo: "everyone",
    takes: "nothing",
    refuses: "nothing",
  },
} satisfies RoutesOf<Tickets>;
```

New in `src/shared/http.ts`; everything that is there stays:

| Name | Meaning |
|---|---|
| `RoutesOf<Module>` | The type of a table. Keys are functions of the module's door; one without a route cannot be reached |
| `fromSignIn`, `fromPath`, `fromQuery(read)`, `fromBody(read)` | Where a field of the request comes from. It has the same name on both sides |
| `text`, `number`, `yesOrNo`, `optional(read)`, `orNone(read)`, `listOf(read)`, `fields({…})` | How it is read. What does not fit becomes a value that the domain refuses. `optional` is for a field that may be missing, `orNone` for `null` with a meaning of its own. Each reader knows JSON and the text of an address, so `fromQuery(number)` is right |
| `openTo` | Missing: a sign-in is needed, and the function is told who asks. `"everyone"`: no sign-in. `"everyone who is signed in"`: a sign-in is needed, but the function is not told who asks |
| `requestFrom(route, asked)`, `answerTo(route, answer)`, `faultsOf(routes)` | For the code of a stack: the request, the status with the body, and what is wrong with a table |
| `notSignedIn` | The body of the 401 |

| The compiler refuses | `faultsOf` reports, and the server does not start |
|---|---|
| a refusal without a status, or a status without a refusal | a field from the path that the address does not have, and the other way round |
| a field that is missing, unknown or of the wrong type | a field from the body of a `GET` |
| a function that the module does not have | a route open to everyone that takes a field from the sign-in |
| `refuses: "nothing"` for a function that can refuse | a route that never says who asks, without `openTo` |
| an optional field that is read without `optional(…)` | an address that comes twice, or a status outside 400 to 499 |

Changes in the text of the contract, section HTTP: the paragraph about the status table describes the route table; a table stays the first choice, and `StatusByReason` with `fieldsOf` stays for a route that a table cannot say. The table of answers gets one row: not signed in, 401, `not-signed-in`. Success is 201 for `POST`, 200 for the others, 204 when there is nothing to say. MINOR, because existing projects stay valid. All five skills are reviewed against it.

## Layout

```
architecture/stacks/nestjs.json                    template
src/shared/nestjs-responses.ts                     template: endpointsOf, sign-in guard, failures
src/hosts/nestjs-server.host.ts                    template: createServer, startJobs, runOnce
src/hosts/<system>.modules.ts                      project: opens stores, builds modules, connects events
src/hosts/nestjs-<system>.host.ts                  project: routes, sign-in and jobs on one server
src/hosts/nestjs-<system>-start.host.ts            project: reads the environment, listens, stops on a signal
src/modules/<module>/presentation/http/
  <module>.http.ts                                 project: the route table
src/modules/<module>/presentation/nestjs/
  <name>.controller.ts                             project, only for what a table cannot say
test/nestjs-<system>.spec.ts                       project: HTTP stories against the real server
```

Registration: layer `presentation`; packages `@nestjs/[^/]+`, `reflect-metadata`, `rxjs`; kind `controller`. A normal module needs no file for NestJS at all.

## What the skill teaches

### 1. A route is a row in a table
`endpointsOf<Tickets>("Tickets", tickets, ticketsRoutes)` in the host makes the controller. A cookie, a file, a stream or a redirect is an ordinary NestJS controller next to it, with `@Public()` and `@SignedInId()` from the template and `@Inject(TOKEN)` for every injection, so `emitDecoratorMetadata` stays off. There are no DTO classes, no `ValidationPipe` and no services.

### 2. Failures have one place
The filter `FailureAnswers` sits on the whole server. It recognises a body that is not JSON by its cause, a `SyntaxError`, not by its text. It logs what broke and tells the caller nothing about it. Other answers of NestJS below 500, such as 404 for an unknown path and 413 for a large body, stay as they are.

### 3. Who asks
The host passes `signIn.signedInIdOf(headers)`. One guard on the whole server closes every route that is not open to everyone, and remembers the answer in a `WeakMap`, so nothing in a request can pretend to be it. Whether this person may do it is a rule of the module. One test walks over all routes with an id in the address: for a thing of someone else the answer must equal the one for an unknown id, and nothing may have changed.

### 4. The server's settings
`createServer` uses `NodeAdapter`: NestJS recommends it, and `/sales/unfinished` finds its route also when `/sales/:id` comes first, which goes wrong on Express. It also:

- refuses changes from other sites (`enableCsrfProtection`). `trustedOrigins` lists the web app's address when that app passes requests on, for browsers that do not send `Sec-Fetch-Site`
- reads every body as JSON, whatever type it claims
- sends security headers, and refuses two routes with one address
- offers `GET /health`, open to everyone, which asks the database

### 5. Events and jobs
- The store saves the event with the change (`arch-application`, `arch-prisma`). `<system>.modules.ts` connects it: `announcements.publish` calls the public API of each receiver. Modules call each other directly when the work needs the answer, and by event for what follows.
- The jobs are one list: `publishEvents`, and the job that finishes open work. A server that is always on runs them with `startJobs`: a run starts only after the last one has ended, and a job that throws is logged and runs again.
- On Vercel timers stand still between requests. There `runOnce` does one round after the answer, and a schedule calls a route with a secret for what was left over. This follows Vercel's documentation and has not been tried on Vercel; the skill says so.
- With several copies of the server, each runs the jobs. That is safe, because a receiver remembers the reference of an event, but it doubles the work. A PostgreSQL lock lets one copy at a time work.
- When a receiver refuses, `publish` throws unless the refusal means "already done"; otherwise the event would be lost silently.
- Every call to the outside has a time limit. Without one, `fetch` gives up after 5 minutes.

The connection of events has nothing to do with NestJS, so its example goes into `arch-application`, section 5, with a table for "call or event". `arch-nestjs` teaches only the jobs.

### 6. Start, stop, build
On `SIGTERM` and `SIGINT`: close the server, which waits for requests in progress; stop the jobs; close the database. A stuck job gets 10 seconds, then its name is logged. This order is written out, not spread over NestJS's shutdown hooks. Node cannot run the sources directly, so esbuild makes one file and leaves the packages outside.

### 7. Two rules about cryptography
- Sign-in uses a random token in a cookie, and the server stores its hash. No JWT: ES256, EdDSA and RS256 are being retired, and a post-quantum signature (ML-DSA-65, 4,681 characters) does not fit into a cookie.
- When Node ends TLS itself, `ecdhCurve: "X25519MLKEM768:secp384r1"`. Behind Vercel or a proxy this is their setting.

### 8. Next to NestJS's own skills
`nest new` installs skills of NestJS. They decide the syntax of NestJS. The contract decides on what they see differently: services that throw NestJS exceptions, reading the table of another feature, and names such as `.service.ts` and `Dto`.

## What was tried

NestJS 12.7.6, Prisma 8.0.1, PostgreSQL 17, Node 26.13.1. Evidence is kept outside the repository.

| Question | Result |
|---|---|
| Do the checkers accept the layout? | Types, names, imports and lint pass with the table in `src/shared/http.ts` |
| Does a real API fit? | 13 of the 17 routes of a board app, in 63 lines. 3 of the others set or clear a cookie |
| Refused, not JSON, broken, not signed in, from another site | 404, 400, 500, 401, 403, with the bodies of the contract |
| Lists, optional fields, `null`, a plain answer that has a field `accepted`, 204 | Right |
| A broken function | The log names the function and its file |
| A request in progress when the server closes | Finished with 201, sale stored as `paid`, exit code 0 |
| A job that never ends | Closing returns after the limit |
| Several copies, 60 sales | 60, 109 and 139 events sent with 1, 2 and 3 copies; 60 with the lock. All points right in every case |
| Someone else's thing | The one test found all 3 planted holes |
| Build | esbuild: one file in under a second |

Not tried: Vercel itself, `GET /health`, a file upload, and a long-lived connection such as SSE during closing.

## How it is tested

- **Contract 1.1, without a model:** readers, `requestFrom`, `answerTo` and `faultsOf` in `http.spec.ts` of the template; planted tables that must not compile.
- **`arch-nestjs`, without a model:** the example in `SKILL.md` becomes a project in `tests/nestjs-project/`. Checks, HTTP stories, stopping, jobs and events run on it. Each safeguard is removed once, and a test has to notice. The database part is skipped without Docker.
- **With a model:** at most 8 paid OpenCode runs, 2 without the skill first. Task: put two finished modules on NestJS, with a sign-in that is given, and send points by event. Checked by requests that the agent has not seen: a borrowed id in the body and in the address, bodies that are not JSON, a request from another site, a broken payment, an event that comes twice, and stopping halfway.
- One fresh reviewer reads each branch at the end.

## Calls made here, open to correction

1. The table goes into `src/shared/http.ts`, not into a new file, so the file-name checker stays as it is.
2. A field has the same name in HTTP and in the request of the use case. A request of another shape gets an ordinary controller.
3. `fromQuery` takes a reader, like `fromBody`. In the trial it read text only.
   Changed after the review of contract 1.1: a separate `numberInText` is gone, because a reader that is wrong for its place could be chosen.
4. `GET /health` is part of the template, because no module owns it.
5. `arch-application` gets the event example, although this is the NestJS skill.
