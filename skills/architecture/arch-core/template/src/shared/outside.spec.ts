import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { askOutside } from "#shared/outside";
import { accept, reject } from "#shared/result";

const logged = vi.spyOn(console, "error");
beforeEach(() => logged.mockImplementation(() => undefined));
afterEach(() => logged.mockReset());

it("gives what the service answers, and logs nothing", async () => {
  expect(await askOutside("charge sale-1", async () => ({ receipt: "r-1" }))).toEqual(accept({ receipt: "r-1" }));
  expect(logged).not.toHaveBeenCalled();
});

it.each([
  { when: "breaks", ask: async () => Promise.reject(new Error("the line is down")), cause: "the line is down" },
  { when: "cannot be called at all", ask: () => { throw new Error("no key"); }, cause: "no key" },
  { when: "takes too long", ask: () => new Promise<never>(() => undefined), cause: "timeout" },
])("gives no-answer when the service $when, and logs what was asked with the cause", async ({ ask, cause }) => {
  expect(await askOutside("charge sale-1", ask, 20)).toEqual(reject("no-answer"));
  expect(logged.mock.calls).toEqual([[expect.stringContaining("charge sale-1"), expect.objectContaining({ message: expect.stringContaining(cause) })]]);
});

it("tells the call when nobody waits for it any more", async () => {
  let signal: AbortSignal | undefined;
  await askOutside("charge sale-1", (given) => ((signal = given), new Promise(() => undefined)), 20);
  expect(signal?.aborted).toBe(true);
});
