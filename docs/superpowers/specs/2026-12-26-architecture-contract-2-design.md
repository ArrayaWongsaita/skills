# Design: architecture contract 2.0, from seven rounds of whole programs

- Date: 2026-12-26
- Status: Built. The owner asked for the rounds, set their limits and left the decisions to the agent; the ones to look at first stand under "Decisions to look at".
- Changes `2026-12-25-architecture-contract-1-design.md` and the designs of `arch-domain`, `arch-application`, `arch-prisma` and `arch-nestjs`. The layout with one folder for each module, words instead of symbols, the route tables, Prisma 8 with joins in SQL, and one skill for each stack stay as they were.

## Intent

Agents write much code. When it has no order, reviewing it and keeping it up costs more than writing it, for a person and for the next agent. The skills have to lead to a project that somebody can review without comments, find their way in, and go on with.

## How it was tried

Three systems were made up for this: a lending service, a hall with courts to book, and a shop with stock, payments and mails. DeepSeek V4.1 Flash built each of them from nothing, through OpenCode, Vibe and Command Code. After each round the skills changed and the next round built again. A change stayed only when no hidden test got worse, and the code became cheaper to read or its tests noticed more.

| Measure | How |
|---|---|
| Right | 25 to 34 hidden tests against the running server, which the builder never saw |
| Its own tests | 60 faults planted in the code: how many do they notice? |
| Cost of reading | tokens of the code that runs and of the specs, and what a fresh reader opens for one question |
| Survives a stop | the program is killed 24 to 60 times in the middle of an order or a cancel and started again; pieces and money are counted (from round 7 on) |

Averages of the builds from nothing, three in each round unless it says otherwise:

| Round | Hidden tests | Planted faults noticed | Code that runs, tokens | Specs, tokens | Right after a stop |
|---|---|---|---|---|---|
| 1, lending | 74 of 75 | 127 of 180 | 19,741 | 10,982 | not tried |
| 2, lending | 75 of 75 | 138 of 180 | 17,253 | 16,671 | not tried |
| 3, lending | 74 of 75 | 147 of 180 | 15,824 | 11,460 | not tried |
| 4, courts | 88 of 90 | 160 of 180 | 17,222 | 17,268 | not tried |
| 5, courts | 90 of 90 | 150 of 180 | 16,448 | 17,889 | not tried |
| 6, courts | 90 of 90 | 153 of 180 | 16,368 | 15,040 | not tried |
| 6, shop, one build | 33 of 33 | 51 of 60 | 24,664 | 21,328 | 24 of 24 |
| 7, shop | 101 of 101 | 170 of 180 | 22,576 | 21,176 | 6 of 24, 48 to 55 of 60, 16 of 24 |
| 7, shop, two builds with one transaction | 67 of 68 | 118 of 120 | 20,433 | 20,880 | 60 of 60 and 60 of 60 |

Some hidden tests of rounds 4 to 7 asked for more than the task said, such as one of two answers that both fit it. An answer that fits the task counts as right here. Read strictly, rounds 5, 6 (shop) and 7 have 87, 32 and 99. One race was added to the hidden tests during round 7: the second shop, which was judged before, loses it in 3 of 10 runs. The one test that failed at the end was the same race, and a real fault: two functions of one store waited for different names. It led to the last change of the guide.

Fresh readers without the skills answered 12 of 12 questions about the shops of round 7.

## What changed

| Contract 1.1 | Contract 2.0 | Because |
|---|---|---|
| The use case loads, decides and saves with a version. A clash is `changed-meanwhile`, and the caller asks again | The store has `change(about, decide)`: it finds, asks the domain and saves, behind one lock | Six of six builds did not live with "ask again": four wrote loops, one of them without an end, and two wrote locks |
| Events wait in a table, and a job sends them. A receiver remembers which ones it knows | Two modules of one program change in one transaction: `together` when the other one can refuse, an event for what follows | Three of four shops lost or doubled pieces of another module when they were killed. With one transaction, one of them that was changed and two that were built from nothing are right 60 of 60 times each, with less code |
| Two kinds of store, in memory and in the database, that share a `.contract` file | One store on the real database. `freshDatabase()` gives empty tables, open connections, and the first row last when a query has no order | The second store repeats every query and passes where the database refuses. And of 37 orders that were taken out of queries, the tests noticed 2 |
| A change locks what it depends on, as a sentence says | The example has one function for these names, and its test sends the same request twenty times, a millisecond apart | Four of six shops locked an order by its request in one function and by its id in the other. The test notices a wrong name 20 of 20 times, against 15 of 20 when all requests start together |
| An entity file with many functions | One decision is one `.rule` with its `.spec` beside it, as a table on shared `.examples` | Entity files grew to 336 lines |
| A service outside is any adapter | `infrastructure/external/`, `askOutside` with a time limit, and one stand-in for the program and all tests | 7 of 15 builds had no time limit for a service outside, and the others each wrote their own |
| `.modules` opens the stores, a host runs them | One function opens, builds and runs. The start file and the tests call the same one | In two of three builds nothing but the tests called the function that the tests tried |
| Whoever changes something asks `pnpm check` | Also `pnpm faults`: it plants faults in the changed lines and names those that no test notices | 36 of 36 new faults noticed, against 28 of 34 and 32 of 36 |

`pnpm check` now also reports: a rule without a spec, what nobody uses any more, a function that stands twice in a module, an optional field or `in` in the core, two imports from one file, and a migration that was edited and not run.

**Gone, because no build needed it:** the spell checker, the client over HTTP, `.contract` and `.client` files, `identifierFrom` (an identifier is a named text), the store in memory beside a database, `runOnce`, and the queue of events. Raw SQL, a controller of its own, a web app on another address, TLS and how to update a project moved into references. The guides and the contract are as long as before: 94,916 characters, and 94,946 on contract 1.1.

## Tried and left out

- A list port that gives the finished view: a field that is worked out then changes the port and the query.
- Checking each row with the domain when it is read: a rule that becomes stricter would make old rows unreadable.
- Serializable transactions: with many requests for one thing, most attempts are thrown away and tried again.
- More words on several outside steps: small trials took the right order with the old words as well. The place where whole builds failed was the other module, and one transaction takes that place away.
- One place for the parts of a change, which the host and the spec of the door both put together: it is one more file to read for a few lines.
- StrykerJS instead of `pnpm faults`: it does not take a condition out of a query.

## Decisions to look at

Each of these was taken for the owner and can be taken back alone:

1. **One transaction for several modules.** They become less separate: a slow listener keeps the locks of the change, a listener that breaks stops it (one that wants to refuse does not compile), and a module that moves into a program of its own has to be connected again, as a service outside.
2. **No store in memory** for a module with a database, so its tests need the PostgreSQL container.
3. **The file kinds `.step` and `.examples`,** and `changeSale` beside `change`.
4. **No optional field and no `in` in the core.** What may be missing is `null`.
5. **`pnpm faults` stands beside `pnpm check`** and not in it: it takes 20 to 60 seconds.
6. **The skills are asked for only when something comes in for the first time.** To go on with a project, the contract and the code are enough.

## A project on contract 1.x

`scaffold.py --upgrade-major` replaces the template. By hand, in this order:

1. Put the stores behind `change` and `changeSale`, named `…Store`, with `storedAs`, and with the same names for both. Drop the version columns and the store in memory.
2. Give every decision its `.rule` and `.spec`, and move what two use cases do with a stored thing into a `.step`.
3. Tell events in `save`, connect the modules in the host, and drop the table of events after the last one is out.
4. Move services outside into `infrastructure/external/`, behind `askOutside`.
5. Build the program in one function of the host, on `runServer`.
6. Follow `pnpm check` for the rest.

## Not tried

- A whole program built with the very last wording: one function for the names of a change, and the first row last. The example of the guide and its tests run with both. In a small trial fresh workers wrote only the store and its test, three with the old wording and two with the new one. Only the new wording led to a test with requests a millisecond apart. The names were right in all five, so the trial does not show that the function helps with them: the test is what catches a wrong name.
- A change request in a project with the new form for two modules.
- Two modules that tell each other in both directions, in a whole program. PostgreSQL ends one of two transactions that wait for each other, and that one runs again by itself, up to four times. This was tried with two transactions only.
- The courts, whose task has other limits, with one transaction for two modules.
- Another model than DeepSeek V4.1 Flash as the builder.
