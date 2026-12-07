import { describe, expect, it } from "vitest";
import { accept, isAccepted, isRejected, reject } from "./result.type";

describe("Result", () => {
  it("tells an accepted result from a rejected one", () => {
    expect(isAccepted(accept(1))).toBe(true);
    expect(isRejected(accept(1))).toBe(false);
    expect(isRejected(reject("no"))).toBe(true);
    expect(isAccepted(reject("no"))).toBe(false);
  });

  it("carries its value or its rejection", () => {
    expect(accept(7).value).toBe(7);
    expect(reject("too small").error).toBe("too small");
  });
});
