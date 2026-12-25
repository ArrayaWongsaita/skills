import { accept, reject, type Result } from "#shared/result";
import { isBlank } from "#shared/words";
import { POINTS_FOR_A_PURCHASE } from "../domain/points.value";
import type { PointsView } from "./points.view";
import type { CustomerId, Reference, RewardsNeeds } from "./rewards.ports";

export type AddPointsRequest = { readonly reference: Reference; readonly customerId: CustomerId };

export async function addPoints({ reference, customerId }: AddPointsRequest, { points }: RewardsNeeds): Promise<Result<PointsView, "customer-is-unknown">> {
  if (isBlank(customerId)) return reject("customer-is-unknown");
  await points.addOnce(reference, customerId, POINTS_FOR_A_PURCHASE);
  return accept({ points: await points.pointsOf(customerId) });
}
