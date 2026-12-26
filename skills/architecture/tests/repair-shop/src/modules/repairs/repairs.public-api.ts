import { countRepairs } from "./application/count-repairs.use-case";
import { listRepairsOf, type ListRepairsOfRequest } from "./application/list-repairs-of-customer.use-case";
import { listRepairs, type ListRepairsRequest } from "./application/list-repairs.use-case";
import { moveRepair, type MoveRepairRequest } from "./application/move-repair.use-case";
import { noteParts, type NotePartsRequest } from "./application/note-parts.use-case";
import { openRepair, type OpenRepairRequest } from "./application/open-repair.use-case";
import type { RepairsNeeds } from "./application/repairs.ports";
import { showRepair, type ShowRepairRequest } from "./application/show-repair.use-case";

export type { RepairView } from "./application/repair.view";
export type { RepairsNeeds } from "./application/repairs.ports";

export type RepairsModule = ReturnType<typeof createRepairs>;

export function createRepairs(needs: RepairsNeeds) {
  return {
    countRepairs: () => countRepairs(needs),
    listRepairs: (request: ListRepairsRequest) => listRepairs(request, needs),
    listRepairsOf: (request: ListRepairsOfRequest) => listRepairsOf(request, needs),
    showRepair: (request: ShowRepairRequest) => showRepair(request, needs),
    openRepair: (request: OpenRepairRequest) => openRepair(request, needs),
    moveRepair: (request: MoveRepairRequest) => moveRepair(request, needs),
    noteParts: (request: NotePartsRequest) => noteParts(request, needs),
  };
}
