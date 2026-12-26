import type { Database } from "../../../../prisma/database";

/** Pretended: the token of ann is "token-of-ann". Only the program of the tests uses it. */
export function prismaSessions(_database: Database) {
  const ended = new Set<string>();
  return {
    personOf: async (token: string) => (ended.has(token) ? null : (/^token-of-(\w+)$/.exec(token)?.[1] ?? null)),
    end: async (token: string) => void ended.add(token),
  };
}
