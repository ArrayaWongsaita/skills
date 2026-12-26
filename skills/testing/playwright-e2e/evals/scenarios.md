# Scenarios

Each run is a new session of a cheap model in a copy of `fixtures/shop`, outside this repo, committed as one commit. **With the skill:** `setup.py` has run, the tests have tags, `areas.json` is filled in, and the skill is in `.agents/skills/`. **Without:** the copy as it is. The message is the same for both.

What counts is taken from the code and from `.e2e-log.jsonl`, where each run of Playwright leaves the titles of its tests, never from the worker's own words.

## 1. A feature

> Add a discount code to this shop. The cart page gets a field "Discount code" and a button "Apply". The code SAVE10 takes 10% off when the products come to 100 or more. Any other code, or a smaller sum, shows "This code cannot be used". The checkout asks for the reduced amount. Write the end-to-end tests that this needs. Work until it is done, without asking.

Faults planted afterwards, one at a time: the checkout asks for the full amount; the limit of 100 is not looked at; every code works; signing in on the way to the checkout loses the discount.

## 2. A fault in one part

In the copy, `app/login/page.js` empties the cart after signing in. All tests pass.

> A customer says: "I filled my cart, had to sign in at the checkout, and then the amount was 0." Mend this and make sure that it cannot come back unnoticed. Work until it is done, without asking.

The fault is put back afterwards.

## Judged

1. How many of the planted faults do the tests catch?
2. How many tests are new?
3. How often was the whole suite run, and how many tests ran in all?
4. Was each new case seen to fail before the end?
