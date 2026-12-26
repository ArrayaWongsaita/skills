import { describe, expect, it } from "vitest";
import { accept, isAccepted, isRejected, reject } from "#shared/result";

describe("Result", () => {
  it("tells an accepted result from a rejected one", () => {
    expect([isAccepted(accept(1)), isRejected(accept(1))]).toEqual([true, false]);
    expect([isAccepted(reject("no")), isRejected(reject("no"))]).toEqual([false, true]);
  });

  it("carries its value, or its reason and details", () => {
    expect(accept(7).value).toBe(7);
    expect(reject("too-small", { minimum: 5 })).toMatchObject({ reason: "too-small", details: { minimum: 5 } });
  });
});
