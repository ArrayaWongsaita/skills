import { aloneWith, type Database, type Transaction } from "../../../../prisma/database";
import type { PointStore } from "../../application/rewards.ports";

export function prismaPoints(database: Database | Transaction): PointStore {
  return {
    pointsOf: async (customerId) => (await database.orm.rewards.Account.first({ customerId }))?.points ?? 0,
    add: (customerId, points) =>
      aloneWith(database, [customerId], async (transaction) => {
        const { Account } = transaction.orm.rewards;
        const found = await Account.first({ customerId });
        const account = { customerId, points: (found?.points ?? 0) + points };
        await Account.upsert({ create: account, update: account });
      }),
  };
}
