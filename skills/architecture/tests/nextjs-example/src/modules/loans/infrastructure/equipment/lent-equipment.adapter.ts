import type { EquipmentModule } from "#modules/equipment/equipment.public-api";
import { isRejected } from "#shared/result";
import type { LoansNeeds } from "../../application/loans.ports";

export function equipmentOfTheCatalog({ showEquipment }: Pick<EquipmentModule, "showEquipment">): LoansNeeds["equipment"] {
  return {
    async find(id) {
      const shown = await showEquipment({ equipmentId: id });
      if (isRejected(shown)) return null;
      const { name, dailyFeeSatang, status } = shown.value;
      return { id, name, dailyFeeSatang, isOffered: status === "offered" };
    },
  };
}
