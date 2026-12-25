import { identifierFrom } from "#shared/identifier";
import { accept, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import { POINTS_FOR_A_PURCHASE } from "../domain/points.rule";
import type { PointsView } from "./points.view";
import type { RewardsNeeds } from "./rewards.ports";

export type AddPointsRequest = { readonly reference: string; readonly customerId: string };
export type AddPointsRejection = "reference-is-missing" | "customer-is-unknown" | "points-were-added-before";

export async function addPoints(request: AddPointsRequest, { points }: RewardsNeeds): Promise<Result<PointsView, AddPointsRejection>> {
  const reference = identifierFrom<"Reference">(request.reference);
  if (isMissing(reference)) return reject("reference-is-missing");
  const customerId = identifierFrom<"Customer">(request.customerId);
  if (isMissing(customerId)) return reject("customer-is-unknown");
  const isAdded = await points.addOnce(reference, customerId, POINTS_FOR_A_PURCHASE);
  if (isAdded) return accept({ points: await points.pointsOf(customerId) });
  return reject("points-were-added-before");
}
