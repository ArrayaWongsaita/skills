import { fields, fromBody, fromPath, fromQuery, listOf, number, text, yesOrNo, type RoutesOf } from "#shared/http";
import type { RepairsModule } from "../../repairs.public-api";

export const repairsRoutes = {
  countRepairs: { route: "GET /repair-counts", openTo: "everyone who is signed in", takes: "nothing", refuses: "nothing" },
  listRepairs: { route: "GET /repairs", openTo: "everyone who is signed in", takes: { stage: fromQuery(text) }, refuses: "nothing" },
  listRepairsOf: { route: "GET /customers/:customerId/repairs", openTo: "everyone who is signed in", takes: { customerId: fromPath }, refuses: "nothing" },
  showRepair: { route: "GET /repairs/:repairId", openTo: "everyone who is signed in", takes: { repairId: fromPath }, refuses: { "repair-is-unknown": 404 } },
  openRepair: {
    route: "POST /repairs",
    openTo: "everyone who is signed in",
    takes: { customerId: fromBody(text), device: fromBody(text), problem: fromBody(text), isUrgent: fromBody(yesOrNo) },
    refuses: { "customer-is-unknown": 404, "device-is-blank": 422, "problem-is-blank": 422, "too-many-repairs": 409 },
  },
  moveRepair: { route: "PUT /repairs/:repairId/stage", openTo: "everyone who is signed in", takes: { repairId: fromPath, stage: fromBody(text) }, refuses: { "repair-is-unknown": 404, "stage-does-not-fit": 409 } },
  noteParts: {
    route: "PUT /repairs/:repairId/parts",
    openTo: "everyone who is signed in",
    takes: { repairId: fromPath, parts: fromBody(listOf(fields({ name: text, count: number, priceSatang: number }))) },
    refuses: { "repair-is-unknown": 404, "repair-is-not-open": 409, "parts-are-missing": 422, "part-is-invalid": 422 },
  },
} satisfies RoutesOf<RepairsModule>;
