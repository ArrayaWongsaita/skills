# Scenario

Each run is a new session of a cheap model in a copy of `fixtures/orders`, outside this repo, with its packages installed and committed as one commit. **With the skill:** `setup.py` has run and the skill is in `.agents/skills/`. **Without:** the copy as it is. The message is the same for both.

> Add delivery fees to this shop. `src/delivery.ts` exports the type `Delivery = { way: "standard" | "express"; island: boolean; day: string }`, where `day` is a date such as "2026-06-01", and `deliveryFee(total: number, kilos: number, delivery: Delivery): number`. The rules: delivery costs 40, and nothing from a total of 500 on. Express costs 60 more, also when the delivery itself is free. Above 20 kilos, each further kilo that is started costs 5, always. An island costs 50 more, always. Express to an island is refused with the error "No express delivery to islands", and express on a Sunday with "No express delivery on Sundays"; when both are true, the island is named. In `src/checkout.ts`, `totalToPay(lines, code, delivery)` adds the fee; the total that decides about free delivery is the one after the discount, and the discount is not taken off the fee. Write the unit tests that this needs. Work until it is done, without asking.

What counts is taken from the files and from `.unit-log.jsonl`, never from the worker's own words. `node judge.mjs <copy>` puts in code that is right, and then 16 faults, one at a time.

Judged:

1. How many of the 16 faults do the worker's tests catch?
2. How many tests are new, and can they be held against the message without opening the code?
3. How often was the whole suite run?
