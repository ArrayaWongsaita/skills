import type { Identifier } from "#shared/identifier";

export type CustomerId = Identifier<"Customer">;

export type PointStore = {
  pointsOf(customerId: CustomerId): Promise<number>;
  /** Two that add points of one customer at once are both counted. */
  add(customerId: CustomerId, points: number): Promise<void>;
};

export type RewardsNeeds = { readonly points: PointStore };
