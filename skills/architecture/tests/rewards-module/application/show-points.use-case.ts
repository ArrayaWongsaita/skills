import { identifierFrom } from "#shared/identifier";
import { accept, reject, type Result } from "#shared/result";
import { isMissing } from "#shared/words";
import type { PointsView } from "./points.view";
import type { RewardsNeeds } from "./rewards.ports";

export type ShowPointsRequest = { readonly customerId: string };

export async function showPoints(request: ShowPointsRequest, { points }: RewardsNeeds): Promise<Result<PointsView, "customer-is-unknown">> {
  const customerId = identifierFrom<"Customer">(request.customerId);
  if (isMissing(customerId)) return reject("customer-is-unknown");
  return accept({ points: await points.pointsOf(customerId) });
}
