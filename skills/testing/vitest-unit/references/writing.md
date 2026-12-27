# Writing a unit test that reads easily

A reviewer should be able to hold the cases against the task without opening the code.

## Cases of one rule: a table

Task: "SAVE10 takes 10% off from 100 on. An expired code is refused."

```ts
import { describe, expect, test } from "vitest";
import { priceWith } from "./discount";

describe("the code SAVE10", () => {
  test.each([
    { total: 99, pays: 99, why: "below the limit" },
    { total: 100, pays: 90, why: "exactly on the limit" },
    { total: 250, pays: 225, why: "the discount grows with the total" },
  ])("takes $total to $pays: $why", ({ total, pays }) => {
    expect(priceWith("SAVE10", total)).toBe(pays);
  });

  test("is refused once it has expired", () => {
    expect(() => priceWith("SAVE10", 100, { today: "2027-01-01" })).toThrow("This code has expired");
  });
});
```

The columns are what goes in, what comes out, and why the row is there. A case of another form, such as a refusal, is a test of its own and not a row with an extra column.

## One case: a plain test

```ts
import { expect, test } from "vitest";
import { cancel } from "./order";

test("a shipped order cannot be cancelled", () => {
  const order = anOrder({ status: "shipped" });

  const result = cancel(order);

  expect(result).toEqual({ ok: false, reason: "already shipped" });
});

function anOrder(changes = {}) {
  return { id: "o-1", customer: "Ann", status: "paid", ...changes };
}
```

Set up, act, look, with a blank line between them. `anOrder` fills in what does not matter, so the one value that decides stands out.

## Rules

**What it says**

- **The title says condition and result,** in the words of the task: "a shipped order cannot be cancelled", not "cancel works" or "returns false".
- **Write the result out:** `pays: 90`, not `total * 0.9`. A test that does the same sum as the code has the same fault.
- **A table has one form:** no `if` in its body, no column that only one row uses.
- **One behaviour, as many `expect`s as it needs.** For several fields of one result, one `toEqual`.
- **A comment only for a reason** that the code cannot show.

**What it leans on**

- **No `let` that `beforeEach` fills.** A function that returns a fresh value reads from top to bottom.
- **Helpers stand below the tests,** or in a file of their own when several test files use them.
- **Hand in what is outside:** `isExpired(code, today)` needs no fake clock. Where the code reads the clock itself, use `vi.useFakeTimers()` with `vi.setSystemTime(…)`, and `vi.useRealTimers()` in `afterEach`.
- **A small stand-in is easier to read than `vi.mock`:** an object with the one method that the code calls. Do not mock modules of your own project to test one that uses them.

**What makes it catch something**

- **Look at what comes out,** not at which inner function was called. `toHaveBeenCalledWith` is for an effect on the outside, such as a mail that is sent.
- **`toThrow` names the message or the class.** An empty `toThrow()` also passes for a typing mistake in the code.
- **Say the value:** `toBe(90)`, not `toBeDefined()`, `toBeTruthy()` or `toBeGreaterThan(0)`.
- **Decimals:** `toBeCloseTo`, or count money in the smallest unit.
- **`await expect(promise).rejects…`:** without `await` the test can end before it looks.
- **A snapshot only for output that nobody would write by hand,** and small enough that a reviewer reads it.

`@vitest/eslint-plugin` checks part of this. When the project has ESLint without it, offer it. It does not see a missing case, or a result that was copied from the code: that is your part.
