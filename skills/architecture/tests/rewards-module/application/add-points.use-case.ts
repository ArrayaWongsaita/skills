import { POINTS_FOR_A_PURCHASE } from "../domain/points.value";
import type { CustomerId, RewardsNeeds } from "./rewards.ports";

export type AddPointsRequest = { readonly customerId: CustomerId };

export async function addPoints({ customerId }: AddPointsRequest, { points }: RewardsNeeds): Promise<void> {
  await points.add(customerId, POINTS_FOR_A_PURCHASE);
}
