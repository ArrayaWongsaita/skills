// The two modules of the examples, connected by src/hosts/box-office.modules.ts of arch-application/SKILL.md.
import { expect, it } from "vitest";
import { createBoxOffice } from "#hosts/box-office.modules";
import { inMemoryPoints } from "#modules/rewards/infrastructure/in-memory/points.adapter";
import { inMemorySales } from "#modules/tickets/infrastructure/in-memory/sales.adapter";
import { accept } from "#shared/result";

type Stores = Parameters<typeof createBoxOffice>[0];

async function afterOneSale(change: (stores: Stores) => Partial<Stores> = () => ({})) {
  let lastNumber = 0;
  const stores = {
    sales: inMemorySales([{ id: "opera", seatsLeft: 5, priceSatang: 5000, version: 0 } as never]),
    points: inMemoryPoints(),
    payments: { charge: async ({ reference }) => accept(`receipt-${reference}` as never) },
    ids: { nextSaleId: () => `sale-${(lastNumber += 1)}` as never },
  } satisfies Stores;
  const boxOffice = createBoxOffice({ ...stores, ...change(stores) });
  expect(await boxOffice.tickets.buySeat({ buyerId: "ann", showId: "opera" })).toMatchObject({ accepted: true });
  const pointsOfAnn = async () => ((await boxOffice.rewards.showPoints({ customerId: "ann" })) as { value: { points: number } }).value.points;
  return { ...boxOffice, ...stores, pointsOfAnn };
}

/** Fails at the first call. */
function brokenOnce<Asked extends readonly unknown[], Answer>(call: (...asked: Asked) => Promise<Answer>) {
  let isBroken = true;
  return async (...asked: Asked) => {
    if (!isBroken) return call(...asked);
    isBroken = false;
    throw new Error("the line is down");
  };
}

it("brings the points of a sale once, however often the events are sent", async () => {
  const { tickets, pointsOfAnn } = await afterOneSale();
  await tickets.publishEvents();
  await tickets.publishEvents();
  expect(await pointsOfAnn()).toBe(10);
});

it("sends an event again when the receiver was broken", async () => {
  const { tickets, pointsOfAnn } = await afterOneSale(({ points }) => ({ points: { ...points, addOnce: brokenOnce(points.addOnce) } }));
  await expect(tickets.publishEvents()).rejects.toThrow("the line is down");
  await tickets.publishEvents();
  expect(await pointsOfAnn()).toBe(10);
});

it("brings the points once when an event goes out twice", async () => {
  const { tickets, sales, pointsOfAnn } = await afterOneSale(({ sales }) => ({ sales: { ...sales, markPublished: brokenOnce(sales.markPublished) } }));
  await expect(tickets.publishEvents()).rejects.toThrow("the line is down");
  await tickets.publishEvents();
  expect(await pointsOfAnn()).toBe(10);
  expect(await sales.unpublishedEvents()).toEqual([]);
});

it("keeps an event that the receiver refuses", async () => {
  const marked: unknown[] = [];
  const nameless = { name: "seat-sold", saleId: "sale-1", showId: "opera", buyerId: "" } as never;
  const { tickets } = await afterOneSale(({ sales }) => ({ sales: { ...sales, unpublishedEvents: async () => [nameless], markPublished: async (event) => void marked.push(event) } }));
  await expect(tickets.publishEvents()).rejects.toThrow(/sale-1.*customer-is-unknown/);
  expect(marked).toEqual([]);
});
