import { expect, it } from "vitest";
import { accept, isAccepted } from "#shared/result";
import { assertChanged, openDatabase, savedWhole } from "../../prisma/database";
import { freshDatabase } from "../../prisma/test-database";
import { salePaid, saleStarted, type PayingSale, type ReceiptNumber, type SaleChange, type SaleId, type Show, type ShowId } from "./domain/sale.entity";
import { prismaSaleLists } from "./infrastructure/prisma/sale-lists.adapter";
import { prismaSales } from "./infrastructure/prisma/sales.adapter";
import { rankedSales } from "./infrastructure/prisma/ranked-sales.adapter";
import { createTickets } from "./tickets.public-api";

const fresh = freshDatabase();

const clash = { accepted: false, reason: "changed-meanwhile" };

async function addShow(id: string, seatsLeft = 5): Promise<Show> {
  await fresh.database.orm.tickets.Show.create({ id, title: `The ${id}`, seatsLeft, priceSatang: 10_000, version: 0 });
  return (await prismaSales(fresh.database).showOf(id as ShowId))!;
}

function started(id: string, show: Show): SaleChange<PayingSale> {
  const change = saleStarted({ id, showId: show.id, buyerId: `buyer-of-${id}` } as never, show);
  if (!isAccepted(change)) throw new Error(change.reason);
  return change.value;
}

const storedSales = async (showId: string) => (await fresh.database.orm.tickets.Sale.where({ showId }).all()).length;

it("sells one seat for one charge to a buyer who asks twice at once, 400 times", async () => {
  let ids = 0;
  const wrong: unknown[] = [];
  for (let round = 0; round < 400; round += 1) {
    const { id: showId } = await addShow(`double-${round}`);
    const charged = new Set<string>();
    const sales = prismaSales(fresh.database);
    const door = createTickets({
      sales,
      payments: { charge: async ({ reference }) => (charged.add(reference), accept(`receipt-${reference}` as ReceiptNumber)) },
      announcements: { publish: async () => undefined },
      ids: { nextSaleId: () => `double-sale-${(ids += 1)}` as SaleId },
    });
    const buy = () => door.buySeat({ buyerId: "ann", showId });
    await Promise.all([buy(), buy()]);
    const last = await buy();
    const seatsLeft = (await sales.showOf(showId))!.seatsLeft;
    if (!last.accepted || seatsLeft !== 4 || charged.size !== 1) wrong.push([round, last, seatsLeft, charged.size]);
  }
  expect(wrong).toEqual([]);
}, 60_000);

it("lets one of twenty simultaneous changes of a show win, and stores nothing of the others", async () => {
  const show = await addShow("crowded", 20);
  const sales = prismaSales(fresh.database);
  const results = await Promise.all(Array.from({ length: 20 }, (_, number) => sales.save(started(`crowded-${number}`, show))));
  expect(results.filter(isAccepted)).toHaveLength(1);
  expect(results.filter((one) => !one.accepted && one.reason === "changed-meanwhile")).toHaveLength(19);
  expect([await storedSales("crowded"), (await sales.showOf(show.id))!.seatsLeft]).toEqual([1, 19]);
});

it("refuses a sale that was saved since it was read", async () => {
  const sales = prismaSales(fresh.database);
  const saved = await sales.save(started("stale-sale", await addShow("stale")));
  if (!saved.accepted) throw new Error(saved.reason);
  const paid = salePaid(saved.value, "receipt" as ReceiptNumber);
  expect((await sales.save({ ...paid, events: [] })).accepted).toBe(true);
  expect(await sales.save({ ...paid, events: [] })).toMatchObject(clash);
});

it("tells a taken key as a clash, and stores nothing of the change", async () => {
  const sales = prismaSales(fresh.database);
  await sales.save(started("taken", await addShow("taken-1")));
  expect(await sales.save(started("taken", await addShow("taken-2")))).toMatchObject(clash);
  expect((await sales.showOf("taken-2" as ShowId))!.seatsLeft).toBe(5);
});

it("tells it as a clash when PostgreSQL stops one of two saves that wait for each other", async () => {
  const sales = prismaSales(fresh.database);
  const pair = async (number: number) => {
    const [one, other] = [await addShow(`one-${number}`), await addShow(`other-${number}`)];
    return [
      { ...started(`forth-${number}`, one), shows: [one, other] },
      { ...started(`back-${number}`, one), shows: [other, one] },
    ];
  };
  const changes = (await Promise.all([1, 2, 3, 4, 5].map(pair))).flat();
  const results = await Promise.all(changes.map((change) => sales.save(change)));
  expect(results.filter(isAccepted)).toHaveLength(5);
  const deadlocks = fresh.database.raw.sql`select deadlocks from pg_stat_database where datname = current_database()`.returnsRow({ deadlocks: "pg/int8@1" }).build();
  await expect.poll(async () => Number((await fresh.database.query(deadlocks))[0]!.deadlocks), { timeout: 5000 }).toBeGreaterThan(0);
}, 20_000);

it("stores nothing when a row turns out to be stale after the first write", async () => {
  await addShow("refused");
  const row = { id: "refused-sale", showId: "refused", buyerId: "ann", priceSatang: 1, status: "paying", receipt: null, version: 1 };
  const result = await savedWhole(fresh.database, async (transaction) => {
    await transaction.orm.tickets.Sale.create(row);
    assertChanged(0);
  });
  expect([result.accepted, await storedSales("refused")]).toEqual([false, 0]);
});

it("throws when the database is gone, because nobody else changed anything", async () => {
  const show = await addShow("unreachable");
  const elsewhere = openDatabase("postgresql://postgres:x@127.0.0.1:1/nothing");
  await expect(prismaSales(elsewhere).save(started("unreachable-sale", show))).rejects.toThrow();
  await elsewhere.close();
});

it("throws at a status that the domain does not know", async () => {
  await addShow("odd");
  await fresh.database.orm.tickets.Sale.create({ id: "odd-sale", showId: "odd", buyerId: "ann", priceSatang: 1, status: "refunded", version: 1 });
  await expect(prismaSales(fresh.database).saleOf("odd-sale" as SaleId)).rejects.toThrow("refunded");
});

it("lists the sales of a show with its title, tells an unknown show from one without sales, and throws at an unknown status", async () => {
  await prismaSales(fresh.database).save(started("listed-sale", await addShow("listed")));
  await addShow("quiet");
  const lists = prismaSaleLists(fresh.database);
  expect(await lists.salesOfShow("listed" as ShowId)).toEqual([{ saleId: "listed-sale", showTitle: "The listed", buyerId: "buyer-of-listed-sale", status: "paying" }]);
  expect(await lists.salesOfShow("quiet" as ShowId)).toEqual([]);
  expect(await lists.salesOfShow("nobody" as ShowId)).toBeNull();
  await fresh.database.orm.tickets.Sale.create({ id: "odd-listed", showId: "listed", buyerId: "ann", priceSatang: 1, status: "refunded", version: 1 });
  await expect(lists.salesOfShow("listed" as ShowId)).rejects.toThrow("refunded");
});

it("throws when an error was caught inside the save, because PostgreSQL then stores nothing", async () => {
  await addShow("swallowed");
  const row = { id: "swallowed-sale", showId: "swallowed", buyerId: "ann", priceSatang: 1, status: "paying", receipt: null, version: 1 };
  const save = savedWhole(fresh.database, async (transaction) => {
    await transaction.orm.tickets.Sale.create(row);
    await transaction.orm.tickets.Sale.create(row).catch(() => undefined);
    return "saved";
  });
  await expect(save).rejects.toThrow();
  expect(await storedSales("swallowed")).toBe(0);
});

it("keeps an amount of money that needs more than 32 bits", async () => {
  await fresh.database.orm.tickets.Show.create({ id: "dear", title: "The dear", seatsLeft: 5, priceSatang: 3_000_000_000, version: 0 });
  const sales = prismaSales(fresh.database);
  const show = (await sales.showOf("dear" as ShowId))!;
  expect(await sales.save(started("dear-sale", show))).toMatchObject({ accepted: true });
  expect((await sales.saleOf("dear-sale" as SaleId))!.priceSatang).toBe(3_000_000_000);
});

it("gives the events in the order in which they happened, also after old ones are gone", async () => {
  const sales = prismaSales(fresh.database);
  const sell = async (id: string) => {
    const saved = await sales.save(started(id, await addShow(`show-of-${id}`)));
    if (!saved.accepted) throw new Error(saved.reason);
    await sales.save(salePaid(saved.value, `receipt-${id}` as ReceiptNumber));
  };
  const waiting = async () => (await sales.unpublishedEvents()).map(({ saleId }) => saleId).filter((id) => id.startsWith("event-"));
  for (const number of [1, 2, 3, 4]) await sell(`event-${number}`);
  for (const event of (await sales.unpublishedEvents()).filter(({ saleId }) => ["event-1", "event-2"].includes(saleId))) await sales.markPublished(event);
  await fresh.database.execute(fresh.database.raw.sql`vacuum`.affectedCount().build());
  for (const number of [5, 6]) await sell(`event-${number}`);
  expect(await waiting()).toEqual(["event-3", "event-4", "event-5", "event-6"]);
});

it("opens few connections, so that many test files can run at once", async () => {
  const slow = fresh.database.raw.sql`select 1 as one from pg_sleep(0.3)`.returnsRow({ one: "pg/int4@1" }).build();
  const watcher = openDatabase(fresh.url);
  const count = watcher.raw.sql`select count(*) as open from pg_stat_activity where datname = current_database() and pid <> pg_backend_pid()`.returnsRow({ open: "pg/int8@1" }).build();
  const all = Promise.all(Array.from({ length: 20 }, () => fresh.database.query(slow)));
  await new Promise((resolve) => setTimeout(resolve, 200));
  const open = Number((await watcher.query(count))[0]!.open);
  await all;
  await watcher.close();
  expect(open).toBeLessThanOrEqual(5);
});

it("ranks the sales of a show with the raw SQL of the skill", async () => {
  await addShow("ranked");
  for (const [id, priceSatang] of [["cheap", 1], ["best", 3], ["middle", 2]] as const) {
    await fresh.database.orm.tickets.Sale.create({ id, showId: "ranked", buyerId: id, priceSatang, status: "paying", receipt: null, version: 1 });
  }
  const ranked = await rankedSales(fresh.database, "ranked");
  expect([...ranked].sort((one, other) => one.place - other.place)).toEqual([{ saleId: "best", place: 1 }, { saleId: "middle", place: 2 }, { saleId: "cheap", place: 3 }]);
});
