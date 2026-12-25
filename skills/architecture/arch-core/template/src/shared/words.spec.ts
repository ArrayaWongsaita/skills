import { describe, expect, it } from "vitest";
import { isBlank, isEmpty, isMissing, isPresent, not } from "#shared/words";

describe("words", () => {
  it("treats null and undefined as missing", () => {
    expect([null, undefined].map((value) => isMissing(value))).toEqual([true, true]);
    expect([null, undefined].map((value) => isPresent(value))).toEqual([false, false]);
  });

  it("treats zero, empty text and false as present", () => {
    expect([0, "", false].map((value) => isPresent(value))).toEqual([true, true, true]);
    expect([0, "", false].map((value) => isMissing(value))).toEqual([false, false, false]);
  });

  it("treats spaces as blank and an empty list as empty", () => {
    expect([isBlank(""), isBlank("  "), isBlank("a")]).toEqual([true, true, false]);
    expect([isEmpty([]), isEmpty([0])]).toEqual([true, false]);
  });

  it("turns a condition around", () => {
    expect([not(true), not(false)]).toEqual([false, true]);
  });
});
