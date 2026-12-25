import type { Database } from "../../../../prisma/database";

/** Pretended: the token of ann is "token-of-ann". Only the program of the tests uses it. */
export function prismaSessions(_database: Database) {
  return { personOf: async (token: string) => /^token-of-(\w+)$/.exec(token)?.[1] ?? null, end: async () => undefined };
}
