import { describe, expect, it } from "vitest";
import { isBlank, isEmpty, isMissing, isPresent, not, timeAfter, timeBefore } from "#shared/words";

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

  it("finds the moment that comes some time after or before another, which stays as it is", () => {
    const noon = new Date("2026-03-01T12:00:00.000Z");
    expect(timeAfter(noon, { hours: 36 })).toEqual(new Date("2026-03-03T00:00:00.000Z"));
    expect(timeAfter(noon, { hours: 1, minutes: 2, seconds: 3, milliseconds: 4 })).toEqual(new Date("2026-03-01T13:02:03.004Z"));
    expect(timeBefore(noon, { hours: 1, minutes: 2, seconds: 3, milliseconds: 4 })).toEqual(new Date("2026-03-01T10:57:56.996Z"));
    expect(noon).toEqual(new Date("2026-03-01T12:00:00.000Z"));
  });
});
