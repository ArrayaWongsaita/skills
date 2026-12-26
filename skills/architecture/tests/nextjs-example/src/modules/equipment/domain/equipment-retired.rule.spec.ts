import { expect, it } from "vitest";
import type { Equipment } from "./equipment.entity";
import { equipmentRetired } from "./equipment-retired.rule";

const drill: Equipment = { id: "e-1", name: "Drill", kind: "tool", dailyFeeSatang: 5000, note: "", status: "offered" };

it("retires once", () => {
  expect(equipmentRetired(drill)).toMatchObject({ value: { status: "retired" } });
  expect(equipmentRetired({ ...drill, status: "retired" })).toMatchObject({ reason: "equipment-is-retired" });
});
