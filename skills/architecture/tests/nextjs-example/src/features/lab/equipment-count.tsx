import { countEquipment } from "./lab.queries";

export async function EquipmentCount() {
  const count = await countEquipment();
  return <p>{`${count} pieces`}</p>;
}
