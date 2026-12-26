import { addPoints, type AddPointsRequest } from "./application/add-points.use-case";
import type { RewardsNeeds } from "./application/rewards.ports";
import { showPoints, type ShowPointsRequest } from "./application/show-points.use-case";

export type { PointStore, RewardsNeeds } from "./application/rewards.ports";

export type Rewards = ReturnType<typeof createRewards>;

export function createRewards(needs: RewardsNeeds) {
  return {
    addPoints: (request: AddPointsRequest) => addPoints(request, needs),
    showPoints: (request: ShowPointsRequest) => showPoints(request, needs),
  };
}
