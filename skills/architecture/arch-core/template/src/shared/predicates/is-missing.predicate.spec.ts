import { describe, expect, it } from "vitest";
import { isMissing, isPresent } from "./is-missing.predicate";

describe("isMissing and isPresent", () => {
  it("treat null and undefined as missing", () => {
    expect(isMissing(null)).toBe(true);
    expect(isMissing(undefined)).toBe(true);
    expect(isPresent(null)).toBe(false);
  });

  it("treat zero, empty text and false as present", () => {
    expect([0, "", false].map((value) => isPresent(value))).toEqual([true, true, true]);
    expect(isMissing(0)).toBe(false);
  });
});
