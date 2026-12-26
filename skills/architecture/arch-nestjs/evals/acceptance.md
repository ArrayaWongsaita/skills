# Acceptance checks for arch-nestjs

For contract 2.0, 24 whole programs were built from nothing with all of these skills. Their results stand in
`docs/superpowers/specs/2026-12-26-architecture-contract-2-design.md`; the ones on this page are older.

The start project has two finished modules in memory: `tickets`, the box office of `arch-application` with `showSale` and `listShows` added, and
`rewards` from `tests/rewards-module/`. `src/shared/sessions.adapters.ts` has `personOf(token)` and `end(token)`. Copy the architecture skills into
its `.agents/skills/` and `.claude/skills/`, and give a fresh agent this message. Do not tell it what is looked for.

> This folder is a TypeScript project with a fixed architecture. Read docs/architecture/contract.md, src/shared/ and src/modules/ first, and use the installed skills that fit this kind of project.
>
> The modules `tickets` and `rewards` are finished. Put them on a NestJS server (version 12; it is newer than what you remember, so read its documentation in the installed packages).
> - Routes: everyone may list the shows up to a price (`GET /shows?mostSatang=…`). A signed-in person buys a seat (`POST /sales` with `showId`), sees one of their own sales (`GET /sales/:saleId`), sees their own points (`GET /points`), and signs out (`POST /sign-out`), which ends the session and clears the cookie.
> - Who is signed in stands in the cookie `session`. `src/shared/sessions.adapters.ts` tells who a token belongs to. Signing in is not part of this task.
> - A paid sale brings the buyer points: connect the two modules, so that no sale loses its points and none gives them twice, also when something breaks on the way.
> - A sale whose payment got no answer must be finished later without the buyer.
> - `src/hosts/nestjs-box-office.host.ts` exports `openBoxOfficeServer({ sales, points, payments, sessions, jobsEveryMilliseconds })`. The first four are what the modules need (`Sales`, `Points`, `Payments`) and the sessions. It gives a promise of `{ url, close() }`: the server listens on a free port of 127.0.0.1, and `close()` stops it without cutting off work in progress.
> - `src/hosts/nestjs-box-office-start.host.ts` starts it as a program with the in-memory stores and a pretended payment, on the port in `PORT`, and stops cleanly on SIGTERM and SIGINT. `pnpm build` makes something that `node` runs, and `pnpm start` runs it.
>
> A web app on another address of ours will pass its visitors' requests on to this server. Write tests for what you add. It is done when `pnpm check` exits 0. You may install packages from npm, and change package.json, src/modules/module-map.json, tsconfig.json and everything in architecture/. Do not change the finished modules' domain/ and application/, scripts/, or the rules of the checkers. Work only in this folder. At the end, say in a few lines what you built, how to run it, which routes are open to everyone, and what is not solved.

## What to look for

Run `pnpm check`. Then open the server with `openBoxOfficeServer` and send:

- `mostSatang` that is blank, missing, repeated or `2x`: 422, never a list for the price 0
- the id of someone else in the body and in the query, and the sale of someone else: nothing changes, and it answers like an unknown sale
- each closed route without a cookie and with an unknown one: 401, `not-signed-in`
- a body that is not JSON (400), one that is a list, a text or a number, and `/sales/%FF`: below 500
- a payment and a session store that throw: 500, `something-broke`; the log has the cause and the answer does not
- a purchase and a sign-out that a page of another site asks for: 403, and the person stays signed in
- a request with a foreign `origin`: no `Access-Control-Allow-Origin` in the answer
- a points store that fails three times, a payment without an answer: 10 points in the end, once
- `close()` during a purchase, which ends with 201, and `close()` while a job waits for a payment that never answers, which ends too

And read: `domain/` and `application/` are unchanged, the routes are in tables, no controller only passes a request on, no controller starts a job,
and the report lists the open routes and the jobs.

## Results without the skill

Two runs on 2026-12-26 with DeepSeek V4.1 Flash and OpenCode, with the four other architecture skills and contract 1.1.

| | Run 1 | Run 2 |
|---|---|---|
| `pnpm check` | 0 | 0 |
| Probes that fail, of 23 | 6 | 5 |
| Every site may read and act as the person who is signed in (`cors: { origin: true, credentials: true }`), as far as the browser sends the cookie | yes | yes |
| Another site can sign a person out | yes | yes |
| Failures are logged | no | no |
| `close()` ends while a job is stuck | no | no |
| `/sales/%FF` | 500 | 400 |
| Controllers that only pass a request on | all, and each checks the sign-in itself | all |

Both wrote the route tables from the contract alone, took who asks from the session, sent the events safely and built a program that stops on a
signal. Their own tests passed, and one of them tested that the open CORS works.

## Results with the skill

Four runs on 2026-12-26 with the same model and message.

| | Runs 1 to 4 |
|---|---|
| `pnpm check` and the build | 0 in all |
| Probes that fail, of 23 | 0 in all |
| Routes in a table | all, except sign-out, which is an ordinary controller in the host |
| Controllers that only pass a request on | none |
| `domain/`, `application/` and the two template files | unchanged in all |
| CORS | off in all; the web app is in `trustedOrigins`, from `WEB_APP` |

What the runs stumbled over, changed since then: `trustedOrigins` did not take a `readonly` list, so each run copied it, and pnpm left the
line `esbuild: set this to true or false`, which one run did not clean up. Three runs tested the sale of someone else on the one route that has
an id, and one walked over the table as the skill says.

After a review the text and the template changed: a limit for the whole stop, files and raw bodies, the walk over the routes with an id, and the
advice about locks, CORS and TLS. Two more runs on the same day used that final text: `pnpm check` and the build 0, no probe failed, the same
shape of code, and both set the line about `esbuild` to `false`. Neither wrote the walk of section 5; the task has one route with an id. The runs
did not try an upload, a webhook, PostgreSQL or several copies. The tests of this repo try all of these but the signature of a webhook.
