import type { Identifier } from "#shared/identifier";

export type CustomerId = Identifier<"Customer">;
export type Reference = Identifier<"Reference">;

export type PointStore = {
  pointsOf(customerId: CustomerId): Promise<number>;
  /** Adds them once for each reference: asked again, it changes nothing. */
  addOnce(reference: Reference, customerId: CustomerId, points: number): Promise<void>;
};

export type RewardsNeeds = { readonly points: PointStore };
