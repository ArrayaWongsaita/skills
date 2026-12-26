// The examples of arch-domain/SKILL.md, run in the sample project by test_template_checks.py.
import { describe, expect, it } from "vitest";
import { isRejected, type Result } from "#shared/result";
import { calendarDayFrom, dayOf } from "./calendar-day.value";
import { guestListFrom } from "./guest-list.value";
import type { HeldReservation } from "./reservation.entity";
import { seatCountFrom, seatsTogether, type SeatCount } from "./seat-count.value";
import { seatsHeld } from "./seats-held.rule";

const heldAt = new Date("2026-05-01T10:00:00Z");

function valueOf<Value>(result: Result<Value, string>): Value {
  if (isRejected(result)) throw new Error(result.reason);
  return result.value;
}

function hold(seats: number): Result<HeldReservation, string> {
  return seatsHeld("reservation-1", { showId: "show-1", seats }, heldAt);
}

describe("seats", () => {
  it.each([Number.NaN, Number.POSITIVE_INFINITY, 0, -1, 1.5, 9])("refuses %s", (seats) => {
    expect(seatCountFrom(seats)).toBeNull();
    expect(hold(seats)).toMatchObject({ reason: "seat-count-is-invalid" });
  });

  it("checks a sum again", () => {
    const five = seatCountFrom(5) as SeatCount;
    const three = seatCountFrom(3) as SeatCount;
    expect(seatsTogether(five, three)).toBe(8);
    expect(seatsTogether(five, five)).toBeNull();
  });
});

describe("a guest list", () => {
  it("refuses an empty list, and names the line of a blank guest", () => {
    expect(guestListFrom([])).toMatchObject({ reason: "guest-list-is-empty" });
    expect(guestListFrom(["Ann", " "])).toMatchObject({ reason: "guest-name-is-blank", details: { line: 2 } });
  });

  it("takes a long list", () => {
    expect(valueOf(guestListFrom(Array.from({ length: 100_000 }, () => "Ann")))).toHaveLength(100_000);
  });
});

describe("a day in Bangkok", () => {
  it("changes at midnight there", () => {
    expect(dayOf(new Date("2026-12-31T16:59:59Z"))).toBe("2026-12-31");
    expect(dayOf(new Date("2026-12-31T17:00:00Z"))).toBe("2027-01-01");
  });

  it("comes from the text of a real day only", () => {
    expect(["2026-12-31", "2028-02-29"].map(calendarDayFrom)).toEqual(["2026-12-31", "2028-02-29"]);
    expect(["", " ", "2026-02-30", "2026-13-01", "2026-1-5", "2026-12", "31/12/2026", "2026-12-31T10:00:00Z"].map(calendarDayFrom)).toEqual(Array(8).fill(null));
  });
});
