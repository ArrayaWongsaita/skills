import { fromBody, fromPath, fromQuery, number, text, type RoutesOf } from "#shared/http";
import type { EquipmentModule } from "../../equipment.public-api";

const description = { name: fromBody(text), kind: fromBody(text), dailyFeeSatang: fromBody(number), note: fromBody(text) };
const wrongDescription = { "name-is-blank": 422, "name-is-too-long": 422, "name-is-taken": 409, "kind-is-unknown": 422, "fee-is-invalid": 422 };

export const equipmentRoutes = {
  listEquipment: { route: "GET /equipment", openTo: "everyone", takes: { words: fromQuery(text), kind: fromQuery(text) }, refuses: "nothing" },
  showEquipment: { route: "GET /equipment/:equipmentId", openTo: "everyone", takes: { equipmentId: fromPath }, refuses: { "equipment-is-unknown": 404 } },
  addEquipment: { route: "POST /equipment", openTo: "everyone who is signed in", takes: description, refuses: wrongDescription },
  changeEquipment: {
    route: "PUT /equipment/:equipmentId",
    openTo: "everyone who is signed in",
    takes: { equipmentId: fromPath, ...description },
    refuses: { ...wrongDescription, "equipment-is-unknown": 404 },
  },
  retireEquipment: {
    route: "POST /equipment/:equipmentId/retirement",
    openTo: "everyone who is signed in",
    takes: { equipmentId: fromPath },
    refuses: { "equipment-is-unknown": 404, "equipment-is-retired": 409 },
  },
} satisfies RoutesOf<EquipmentModule>;
