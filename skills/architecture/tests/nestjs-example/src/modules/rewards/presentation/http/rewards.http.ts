import { fromSignIn, type RoutesOf } from "#shared/http";
import type { Rewards } from "../../rewards.public-api";

export const rewardsRoutes = {
  showPoints: { route: "GET /points", takes: { customerId: fromSignIn }, refuses: "nothing" },
} satisfies RoutesOf<Rewards>;
