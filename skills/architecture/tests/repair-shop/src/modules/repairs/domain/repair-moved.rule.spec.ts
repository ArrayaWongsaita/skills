import { expect, it } from "vitest";
import type { Part, Repair, Stage } from "./repair.entity";
import { partsNoted, repairMoved } from "./repair-moved.rule";

const repair = (stage: Stage): Repair => ({ id: "r-1", customerId: "c-1", customerName: "Ann", device: "Laptop", problem: "hot", isUrgent: false, openedOn: "2026-03-10", stage, parts: [] });
const fan: Part = { name: " Fan ", count: 1, priceSatang: 0 };

it.each([["waiting", "in-repair"], ["in-repair", "ready"], ["ready", "collected"]] as const)("goes from %s to %s, and from nowhere else", (from, to) => {
  expect(repairMoved(repair(from), to)).toMatchObject({ value: { stage: to } });
  expect(repairMoved(repair("collected"), to)).toMatchObject({ reason: "stage-does-not-fit" });
});

it.each([
  ["before the repair began", "waiting", [fan], "repair-is-not-open"],
  ["none", "in-repair", [], "parts-are-missing"],
  ["one without a name", "in-repair", [fan, { ...fan, name: "" }], "part-is-invalid"],
  ["half a part", "in-repair", [{ ...fan, count: 0.5 }], "part-is-invalid"],
  ["no part at all", "in-repair", [{ ...fan, count: 0 }], "part-is-invalid"],
  ["a price below nothing", "in-repair", [{ ...fan, priceSatang: -1 }], "part-is-invalid"],
  ["a price above the limit", "in-repair", [{ ...fan, priceSatang: 10_000_001 }], "part-is-invalid"],
] as const)("refuses parts: %s", (_, stage, parts, reason) => {
  expect(partsNoted(repair(stage), parts)).toMatchObject({ reason });
});

it("notes parts at the limits", () => {
  expect(partsNoted(repair("in-repair"), [fan, { ...fan, priceSatang: 10_000_000 }])).toMatchObject({ value: { parts: [{ name: "Fan" }, {}] } });
});
