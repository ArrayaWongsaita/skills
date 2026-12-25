import { accept, reject, type Result } from "#shared/result";
import { isBlank } from "#shared/words";
import { POINTS_FOR_A_PURCHASE } from "../domain/points.rule";
import type { PointsView } from "./points.view";
import type { CustomerId, Reference, RewardsNeeds } from "./rewards.ports";

export type AddPointsRequest = { readonly reference: Reference; readonly customerId: CustomerId };
export type AddPointsRejection = "customer-is-unknown" | "points-were-added-before";

export async function addPoints({ reference, customerId }: AddPointsRequest, { points }: RewardsNeeds): Promise<Result<PointsView, AddPointsRejection>> {
  if (isBlank(customerId)) return reject("customer-is-unknown");
  const isAdded = await points.addOnce(reference, customerId, POINTS_FOR_A_PURCHASE);
  if (isAdded) return accept({ points: await points.pointsOf(customerId) });
  return reject("points-were-added-before");
}
