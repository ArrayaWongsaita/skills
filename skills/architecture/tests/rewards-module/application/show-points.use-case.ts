import type { PointsView } from "./points.view";
import type { CustomerId, RewardsNeeds } from "./rewards.ports";

export type ShowPointsRequest = { readonly customerId: CustomerId };

export async function showPoints({ customerId }: ShowPointsRequest, { points }: RewardsNeeds): Promise<PointsView> {
  return { points: await points.pointsOf(customerId) };
}
