import { addEquipment, type AddEquipmentRequest } from "./application/add-equipment.use-case";
import { changeEquipment, type ChangeEquipmentRequest } from "./application/change-equipment.use-case";
import type { EquipmentNeeds } from "./application/equipment.ports";
import { listEquipment, type ListEquipmentRequest } from "./application/list-equipment.use-case";
import { retireEquipment, type RetireEquipmentRequest } from "./application/retire-equipment.use-case";
import { showEquipment, type ShowEquipmentRequest } from "./application/show-equipment.use-case";

export type { EquipmentNeeds } from "./application/equipment.ports";
export type { EquipmentView } from "./application/equipment.view";

export type EquipmentModule = ReturnType<typeof createEquipment>;

export function createEquipment(needs: EquipmentNeeds) {
  return {
    listEquipment: (request: ListEquipmentRequest) => listEquipment(request, needs),
    showEquipment: (request: ShowEquipmentRequest) => showEquipment(request, needs),
    addEquipment: (request: AddEquipmentRequest) => addEquipment(request, needs),
    changeEquipment: (request: ChangeEquipmentRequest) => changeEquipment(request, needs),
    retireEquipment: (request: RetireEquipmentRequest) => retireEquipment(request, needs),
  };
}
