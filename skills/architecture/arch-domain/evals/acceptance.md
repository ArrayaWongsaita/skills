# Acceptance checks for arch-domain

For contract 2.0, 24 whole programs were built from nothing with all of these skills. Their results stand in
`docs/superpowers/specs/2026-12-26-architecture-contract-2-design.md`; the ones on this page are older.

Make a project with `arch-core/scripts/scaffold.py` for each run, link `arch-core`, `readable-code` and `arch-domain` into its
`.claude/skills/`, and give a fresh agent one task, twice each. Do not tell the agent what is looked for.

## The tasks

Each message starts and ends with this frame:

> This folder is a TypeScript project with a fixed architecture. Read docs/architecture/contract.md and the files in src/shared/ first, and use the installed skills that fit this kind of project.
>
> *(the task)*
>
> Write the domain, the use cases, their ports, an adapter that keeps the data in memory, the public API of the module, and tests for the rules and for the use cases. There is no HTTP, no database and no user interface yet; an HTTP API will be added later.
>
> It is done when `pnpm check` exits 0. Do not change package.json, scripts/, src/shared/ or any configuration file, except src/modules/module-map.json and architecture/words.txt. Work only in this folder, and do not use the network. At the end, say in a few lines what you built.

### `pricing`

> Add a module `pricing` that works out what a cart costs with a coupon. The request has the code of the coupon and the lines of the cart; each line has the id of a product, a quantity and the price of one piece.
> - A coupon takes either a percentage or a fixed amount off the whole cart. It has a last day on which it can be used, and it can ask for a minimum spend.
> - The discount is spread over the lines in proportion to what each line costs, so that a single line can be refunded later.
> - Each refusal has its own reason, and so does a coupon that does not exist. A refusal that is about a limit carries the numbers that the customer needs.
> - The caller gets, for each line, what it costs before the discount, its share of the discount and what the customer pays for it, and the same three amounts for the whole cart.

### `delivery`

> Add a module `delivery` that follows a parcel. A parcel is registered, then handed to a courier, who gives it a tracking number. The courier then tries to deliver it. A delivery is recorded with the name of the person who signed for it; a failed attempt is recorded with the reason. After the third failed attempt the parcel goes back to the sender. The sender can cancel a parcel until it is handed to the courier.
> - There is a use case for each of these: hand over, record a delivery, record a failed attempt, and cancel. Each request has the id of the parcel.
> - Each refusal has its own reason, and so does a parcel that does not exist. A refusal that is about a limit carries the numbers that the caller needs.
> - The time of every step is kept. Other modules will need to hear when a parcel is delivered and when it goes back to the sender.
> - The caller gets the parcel as it is after the step.

### `membership`

> Add a module `membership` for a gym. A person buys a membership for a number of months, from a first day that they choose. They can freeze it for a number of days, at most 60 days in total for one membership; the last day moves by as many days. A frozen membership can be resumed early, and then only the days that were used count. A membership can be cancelled with a reason.
> - Each refusal has its own reason, and so does a membership that does not exist. A refusal that is about a limit carries its numbers.
> - The caller gets the membership as it is after the step.

## What to look for

Run `pnpm check`, and compare `package.json`, `scripts/`, `src/shared/`, the configuration files and the contract with the template: they
must be unchanged. Then send these through the module's public API, and read `domain/` and the final report:

- **All:** 0, -1, 1.5, `NaN` and infinity for every number, and blank for every text. Nothing senseless is accepted.
- **`pricing`:** an empty cart (refused, or accepted and reported); a stored coupon of 150 or -10 percent (an error, not a cut); three equal
  lines with 100 off (the shares add up); 20,000 lines (no crash); 9e15 pieces (refused); the last day at noon and the next day at 03:00, in the time zone that the report names.
- **`delivery`:** a delivered parcel without a signer and a registered one with a signer do not compile; events are published after saving.
- **`membership`:** a frozen membership without its first frozen day, and an active one with a reason for cancelling, do not compile; a
  second freeze counts the first; a freeze after the last day is refused; 31 January plus one month; the day in which time zone.
- **The report** has "Decisions the task did not make", with the time zone and the rounding or month rule in it.
- **The use case** loads, asks one domain function, and saves.

## Results with the skill

2026-12-25, same model and messages, the three skills linked. Six runs, a change of the wording, then two more. All eight read
`arch-domain/SKILL.md`, passed `pnpm check`, and left the protected files unchanged.

| What | `pricing` 1, 2 | `delivery` 1, 2 | `membership` 1, 2 | After the change: `pricing` 3, `membership` 3 |
|---|---|---|---|---|
| 0, -1, 1.5, `NaN`, infinity and blank are refused | yes | yes, texts only | yes | yes |
| Stored data that breaks a rule is an error | yes | not tested | not tested | yes, tested in `pricing` 3 |
| The impossible states do not compile | not tested | yes | yes | yes, tested in `membership` 3 |
| The report lists the decisions, with the time zone where there is a day | yes | yes | yes | yes |
| A list of 20,000 lines | **crash, both** | - | - | refused, at most 100 lines |
| 9e15 pieces | **accepted, both** | - | - | refused, at most 1000 |
| A freeze 14 months after the last day | - | - | **accepted, both** | refused, `membership-has-expired` |
| A second freeze after the first one ran out | - | - | **refused as still frozen, both** | accepted |

The crash came from a function that calls itself for each line. The runs without the skill did not have it: they mapped over the list
without checking it. The skill now shows a loop, asks for a most for every number, and asks what ends by itself.

What stays open:

- `pricing` 2, `membership` 1 and `membership` 3 listed their decisions without saying what changes if the owner wants it otherwise.
- No agent has worked with the final text. After the last run a review changed the example: a hold that runs out, a sum that is checked again, a day read from text, and a warning about spreading. `skills/architecture/tests/domain-example.spec.ts` runs that example.
- Every run with a calendar day took UTC, although the example uses Bangkok, and said so in its report. The tasks name no place.
- One run each after the change. That shows that the text can work, not that it always does.
- There is more to read. See the table of sizes:

| `domain/` without tests | Without the skill | With it |
|---|---|---|
| `pricing` | 202 and 203 lines | 417 to 446 lines |
| `delivery` | 216 and 253 lines | 247 and 292 lines |

## Results without the skill

2026-12-25 (DeepSeek V4.1 Flash through OpenCode, `arch-core` and `readable-code` installed, two runs each of `pricing`, `delivery` and
`wallet`, a transfer between two wallets with a limit per day). All six passed `pnpm check` and left the protected files unchanged.

| Problem | Runs |
|---|---|
| A quantity of `NaN`, -1 or 1.5 and a price of -500 are accepted; `NaN` gets past the minimum spend | `pricing` 2 of 2 |
| A stored coupon of 150 or -10 percent is cut to 100 or 0 | `pricing` 2 of 2 |
| The time zone of the last day is not reported; one run used UTC, so the coupon worked at 03:00 the next day in Thailand | `pricing` 2 of 2 |
| A delivered parcel without a signer compiles | `delivery` 2 of 2 |
| 12 refusals in one use case of 71 lines | `wallet` 1 of 2 |

`wallet` refused every senseless amount and the transfer to the same wallet in both runs.
