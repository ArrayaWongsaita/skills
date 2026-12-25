import type { Identifier } from "#shared/identifier";

export type CustomerId = Identifier<"Customer">;
export type Reference = Identifier<"Reference">;

export type Points = {
  pointsOf(customerId: CustomerId): Promise<number>;
  /** Says false when the reference was used before. Nothing changes then. */
  addOnce(reference: Reference, customerId: CustomerId, points: number): Promise<boolean>;
};

export type RewardsNeeds = { readonly points: Points };
