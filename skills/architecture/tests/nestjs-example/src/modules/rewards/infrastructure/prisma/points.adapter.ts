import { aloneWith, type Database } from "../../../../prisma/database";
import type { PointStore } from "../../application/rewards.ports";

export function prismaPoints(database: Database): PointStore {
  return {
    async pointsOf(customerId) {
      const credits = await database.orm.rewards.Credit.where({ customerId }).all();
      return credits.reduce((sum, { points }) => sum + points, 0);
    },
    addOnce: (reference, customerId, points) =>
      aloneWith(database, [reference], async (transaction) => {
        const { Credit } = transaction.orm.rewards;
        if ((await Credit.where({ reference }).first()) === null) await Credit.create({ reference, customerId, points });
      }),
  };
}
