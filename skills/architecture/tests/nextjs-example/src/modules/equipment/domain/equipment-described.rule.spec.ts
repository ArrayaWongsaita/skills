import { expect, it } from "vitest";
import type { Equipment, EquipmentId } from "./equipment.entity";
import { equipmentDescribed } from "./equipment-described.rule";

const drill: Equipment = { id: "e-1", name: "Drill", kind: "tool", dailyFeeSatang: 5000, note: "", status: "offered" };
const asked = { name: " Lamp ", kind: "light", dailyFeeSatang: 100, note: " warm " };
const newId: EquipmentId = "e-2";

it.each([
  ["a name without letters", { name: "  " }, "name-is-blank"],
  ["a name of 61 letters", { name: "x".repeat(61) }, "name-is-too-long"],
  ["a kind that nobody knows", { kind: "boat" }, "kind-is-unknown"],
  ["99 satang", { dailyFeeSatang: 99 }, "fee-is-invalid"],
  ["1000001 satang", { dailyFeeSatang: 1_000_001 }, "fee-is-invalid"],
  ["half a satang", { dailyFeeSatang: 100.5 }, "fee-is-invalid"],
  ["the name of another one", { name: "dRILL" }, "name-is-taken"],
])("refuses %s", (_, change, reason) => {
  expect(equipmentDescribed(newId, { ...asked, ...change }, [drill])).toMatchObject({ reason });
});

it("accepts the limits, and its own name again", () => {
  expect(equipmentDescribed(newId, { ...asked, name: "x".repeat(60) }, [drill])).toMatchObject({ value: { note: "warm", status: "offered" } });
  expect(equipmentDescribed(drill.id, { ...asked, name: "drill", dailyFeeSatang: 1_000_000 }, [drill])).toMatchObject({ value: { name: "drill" } });
});
