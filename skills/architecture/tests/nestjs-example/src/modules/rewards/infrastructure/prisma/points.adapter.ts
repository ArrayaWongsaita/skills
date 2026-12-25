import { isAccepted } from "#shared/result";
import { savedWhole, type Database } from "../../../../prisma/database";
import type { Points } from "../../application/rewards.ports";

export function prismaPoints(database: Database): Points {
  return {
    async pointsOf(customerId) {
      const credits = await database.orm.rewards.Credit.where({ customerId }).all();
      return credits.reduce((sum, { points }) => sum + points, 0);
    },
    async addOnce(reference, customerId, points) {
      return isAccepted(await savedWhole(database, (transaction) => transaction.orm.rewards.Credit.create({ reference, customerId, points })));
    },
  };
}
