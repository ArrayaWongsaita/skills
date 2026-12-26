// What the store of arch-prisma/SKILL.md and src/prisma/database.ts promise, on PostgreSQL. Run by test_prisma.py.
import { expect, it } from "vitest";
import { createTickets } from "#modules/tickets/tickets.public-api";
import { prismaSaleLists } from "#modules/tickets/infrastructure/prisma/sale-lists.adapter";
import { prismaSales } from "#modules/tickets/infrastructure/prisma/sales.adapter";
import type { Sale } from "#modules/tickets/domain/sale.entity";
import { rankedSales } from "#modules/tickets/infrastructure/prisma/ranked-sales.adapter";
import { accept, isAccepted, reject } from "#shared/result";
import { allOrNothing, aloneWith, openDatabase, ping, type Database, type Transaction } from "../src/prisma/database";
import { freshDatabase } from "../src/prisma/test-database";

const fresh = freshDatabase();
const addShow = (id: string, seats = 5, priceSatang = 10_000) => fresh.database.orm.tickets.Show.create({ id, title: `The ${id}`, seats, priceSatang });
const saleRow = (id: string, showId: string) => ({ id, showId, buyerId: "ann", priceSatang: 1, status: "paying", receipt: null }) as const;
const storedSales = async (showId: string) => (await fresh.database.orm.tickets.Sale.where({ showId }).all()).length;
const salesOn = (source: Database | Transaction) => prismaSales(source, () => ({ "seat-sold": [] }));

let lastNumber = 0;
function ticketsOn(database: Database, charged = new Set<string>()) {
  const payments = { charge: async ({ reference }: { readonly reference: string }) => (charged.add(reference), accept(`receipt-${reference}`)) };
  const door = createTickets({ sales: salesOn(database), payments, ids: { nextSaleId: () => `sale-${(lastNumber += 1)}` } });
  return { door, charged };
}

// Stands first: every test after it opens the connections by itself.
it("starts with all its connections open, so that requests at once really meet", async () => {
  const open = fresh.database.raw.sql`select count(*)::int as open from pg_stat_activity where datname = current_database()`.returnsRow({ open: "pg/int4@1" }).build();
  expect(await fresh.database.query(open)).toEqual([{ open: 5 }]);
});

it("sells twenty seats to fifty buyers who ask two copies of the program at once", async () => {
  await addShow("crowded", 20);
  const other = openDatabase(fresh.url, 5);
  const charged = new Set<string>();
  const copies = [ticketsOn(fresh.database, charged).door, ticketsOn(other, charged).door];
  const answers = await Promise.all(Array.from({ length: 50 }, (_, number) => copies[number % 2]!.buySeat({ buyerId: `buyer-${number}`, showId: "crowded" })));
  await other.close();
  expect([answers.filter(isAccepted).length, charged.size, await storedSales("crowded")]).toEqual([20, 20, 20]);
});

it("sells one seat for one charge to a buyer who asks twice at once, 100 times", async () => {
  const wrong: unknown[] = [];
  for (let round = 0; round < 100; round += 1) {
    const showId = `double-${round}`;
    await addShow(showId);
    const { door, charged } = ticketsOn(fresh.database);
    const answers = await Promise.all([door.buySeat({ buyerId: "ann", showId }), door.buySeat({ buyerId: "ann", showId })]);
    if (!answers.every(isAccepted) || charged.size !== 1 || (await storedSales(showId)) !== 1) wrong.push([round, answers, charged.size]);
  }
  expect(wrong).toEqual([]);
}, 60_000);

it("keeps a sale paid when its buyer asks again while it is being paid", async () => {
  await addShow("again");
  const ann = { id: "ann-again", showId: "again", buyerId: "ann", priceSatang: 1, status: "paying" } as const;
  await salesOn(fresh.database).change({ showId: "again", buyerId: "ann" }, () => accept({ sale: ann, events: [] }));
  const askedAgain: Promise<unknown>[] = [];
  const sales = prismaSales(fresh.database, () => ({
    "seat-sold": [async () => {
      askedAgain.push(salesOn(fresh.database).change({ showId: "again", buyerId: "ann" }, ({ salesOfBuyer }) => accept({ sale: salesOfBuyer[0]!, events: [] })));
      await new Promise((resolve) => setTimeout(resolve, 100));
    }],
  }));
  await sales.changeSale(ann, () => accept({ sale: { ...ann, status: "paid", receipt: "receipt-1" }, events: [{ name: "seat-sold", saleId: ann.id, showId: "again", buyerId: "ann" }] }));
  await Promise.all(askedAgain);
  expect(await fresh.database.orm.tickets.Sale.first({ id: ann.id })).toMatchObject({ status: "paid", receipt: "receipt-1" });
});

it("lets no two wait for each other, in whatever order they name the same things", async () => {
  const pairs = Array.from({ length: 40 }, (_, number) => (number % 2 === 0 ? ["one", "other"] : ["other", "one"]));
  const slow = fresh.database.raw.sql`select 1 as one from pg_sleep(0.002)`.returnsRow({ one: "pg/int4@1" }).build();
  await Promise.all(pairs.map((names) => aloneWith(fresh.database, names, async (transaction) => await transaction.query(slow))));
});

it("stores nothing when the work throws after the first write", async () => {
  await addShow("refused");
  const work = aloneWith(fresh.database, ["refused"], async (transaction) => {
    await transaction.orm.tickets.Sale.create(saleRow("refused-sale", "refused"));
    throw new Error("the second half is missing");
  });
  await expect(work).rejects.toThrow("the second half is missing");
  expect(await storedSales("refused")).toBe(0);
});

it("stores all parts of one work, or none when a later part refuses or breaks", async () => {
  await addShow("parts");
  const sale = { id: "part-sale", showId: "parts", buyerId: "ann", priceSatang: 1, status: "paying" } as const;
  const together = allOrNothing(fresh.database, (transaction) => ({ sales: salesOn(transaction) }));
  const sellAnd = (end: () => ReturnType<typeof accept<string>> | ReturnType<typeof reject<"voucher-is-used">>) =>
    together(async ({ sales }) => {
      await sales.change({ showId: "parts", buyerId: "ann" }, () => accept({ sale, events: [] }));
      return end();
    });
  expect(await sellAnd(() => reject("voucher-is-used"))).toMatchObject({ accepted: false, reason: "voucher-is-used" });
  await expect(sellAnd(() => { throw new Error("the second half is missing"); })).rejects.toThrow("the second half is missing");
  expect(await storedSales("parts")).toBe(0);
  expect(await sellAnd(() => accept("both"))).toEqual(accept("both"));
  expect(await storedSales("parts")).toBe(1);
});

it("lets others wait for a part until the whole has ended", async () => {
  const order: string[] = [];
  let next: Promise<unknown> | undefined;
  await allOrNothing(fresh.database, (transaction) => transaction)(async (transaction) => {
    await aloneWith(transaction, ["part"], async () => order.push("the part"));
    next = aloneWith(fresh.database, ["part"], async () => order.push("who waits"));
    await new Promise((resolve) => setTimeout(resolve, 100));
    order.push("the end of the whole");
    return accept(undefined);
  });
  await next;
  expect(order).toEqual(["the part", "the end of the whole", "who waits"]);
});

it("runs the whole again when PostgreSQL ends one of two that wait for each other", async () => {
  let started = 0;
  const both = async (first: string, second: string) =>
    allOrNothing(fresh.database, (transaction) => transaction)(async (transaction) => {
      await aloneWith(transaction, [first], async () => (started += 1));
      while (started < 2) await new Promise((resolve) => setTimeout(resolve, 5));
      await aloneWith(transaction, [second], async () => undefined);
      return accept(first);
    });
  expect(await Promise.all([both("one", "other"), both("other", "one")])).toEqual([accept("one"), accept("other")]);
  expect(started).toBe(3);
});

it("stores a part again only with the whole", async () => {
  await addShow("nested");
  const sale = { id: "nested-sale", showId: "nested", buyerId: "ann", priceSatang: 1, status: "paying" } as const;
  const whole = allOrNothing(fresh.database, (transaction) => allOrNothing(transaction, salesOn));
  const refused = await whole(async (part) => {
    await part((sales) => sales.change({ showId: "nested", buyerId: "ann" }, () => accept({ sale, events: [] })));
    return reject("too-late");
  });
  expect([refused.accepted, await storedSales("nested")]).toEqual([false, 0]);
});

it("stores a sale with what its listener stores, or neither", async () => {
  await addShow("heard");
  let breaks = true;
  const sales = prismaSales(fresh.database, (transaction) => ({
    "seat-sold": [async ({ saleId }) => {
      await transaction.orm.tickets.Show.create({ id: `heard-${saleId}`, title: "", seats: 0, priceSatang: 0 });
      if (breaks) throw new Error("the line is down");
    }],
  }));
  const key = { id: "heard-sale", showId: "heard", buyerId: "ann" };
  const sell = () => sales.change(key, () => accept({ sale: { ...key, priceSatang: 1, status: "paying" }, events: [{ name: "seat-sold", saleId: key.id, showId: key.showId, buyerId: key.buyerId }] }));
  const stored = async () => [await storedSales("heard"), (await fresh.database.orm.tickets.Show.where({ id: "heard-heard-sale" }).all()).length];
  await expect(sell()).rejects.toThrow("the line is down");
  expect(await stored()).toEqual([0, 0]);
  breaks = false;
  await sell();
  expect(await stored()).toEqual([1, 1]);
});

it("throws when an error was caught inside the work, because PostgreSQL then stores nothing", async () => {
  await addShow("swallowed");
  const work = aloneWith(fresh.database, ["swallowed"], async (transaction) => {
    await transaction.orm.tickets.Sale.create(saleRow("swallowed-sale", "swallowed"));
    await transaction.orm.tickets.Sale.create(saleRow("swallowed-sale", "swallowed")).catch(() => undefined);
    return "saved";
  });
  await expect(work).rejects.toThrow();
  expect(await storedSales("swallowed")).toBe(0);
});

it("tells PostgreSQL to end a transaction whose program is gone, and only that one", async () => {
  const limit = fresh.database.raw.sql`select current_setting('idle_in_transaction_session_timeout') as "limit"`.returnsRow({ limit: "pg/text@1" }).build();
  const inside = await aloneWith(fresh.database, ["limit"], async (transaction) => await transaction.query(limit));
  expect([inside, await fresh.database.query(limit)]).toEqual([[{ limit: "10s" }], [{ limit: "0" }]]);
});

it("throws when the database is gone", async () => {
  const elsewhere = openDatabase("postgresql://postgres:x@127.0.0.1:1/nothing");
  await expect(ticketsOn(elsewhere).door.buySeat({ buyerId: "ann", showId: "opera" })).rejects.toThrow();
  await expect(ping(elsewhere)).rejects.toThrow();
  await expect(ping(fresh.database)).resolves.toBeUndefined();
  await elsewhere.close();
});

it("stores no status that the domain does not know", async () => {
  await addShow("odd");
  await expect(fresh.database.orm.tickets.Sale.create({ ...saleRow("odd-sale", "odd"), status: "refunded" as never })).rejects.toThrow();
});

it("saves a sale whole, and takes the receipt away from one that has none any more", async () => {
  await addShow("whole");
  const sales = salesOn(fresh.database);
  const key = { id: "whole-sale", showId: "whole", buyerId: "ann", priceSatang: 1 };
  const save = (sale: Sale) => sales.change({ showId: "whole", buyerId: "ann" }, () => accept({ sale, events: [] }));
  const stored = async () => (await sales.changeSale({ ...key, status: "paying" }, (sale) => accept({ sale, events: [] }))).value.sale;
  await save({ ...key, status: "paid", receipt: "r-1" });
  expect(await stored()).toMatchObject({ status: "paid", receipt: "r-1" });
  await save({ ...key, status: "declined" });
  expect(await stored()).toMatchObject({ status: "declined", receipt: null });
  const withoutColumn = { ...key, status: "paying", isGift: true } as const;
  await expect(save(withoutColumn)).rejects.toThrow("isGift");
});

it.each(["busy-show", "busy-buyer"])("changes a sale only after everyone who names its %s", async (name) => {
  await addShow("busy-show");
  const sale = { ...saleRow("busy-sale", "busy-show"), buyerId: "busy-buyer" };
  await fresh.database.orm.tickets.Sale.create(sale);
  const order: string[] = [];
  const changing = await aloneWith(fresh.database, [name], async () => {
    const changed = salesOn(fresh.database).changeSale({ ...sale }, (found) => (order.push("the sale"), accept({ sale: found, events: [] })));
    await new Promise((resolve) => setTimeout(resolve, 100));
    order.push("who was first");
    return { changed };
  });
  await changing.changed;
  expect(order).toEqual(["who was first", "the sale"]);
});

it("throws when a sale is gone that a step goes on with", async () => {
  const gone = saleRow("gone-sale", "nowhere");
  await expect(salesOn(fresh.database).changeSale(gone, (sale) => accept({ sale, events: [] }))).rejects.toThrow();
});

it.each([1, 2])("begins with empty tables that count from 1, test %i", async () => {
  const { sql } = fresh.database.raw;
  await fresh.database.execute(sql`create table if not exists tickets.counted (position bigserial primary key)`.affectedCount().build());
  expect([await fresh.database.orm.tickets.Show.all(), await fresh.database.orm.tickets.Sale.all()]).toEqual([[], []]);
  await addShow("counted");
  const add = sql`insert into tickets.counted default values returning position::int as position`.returnsRow({ position: "pg/int4@1" }).build();
  expect(await fresh.database.query(add)).toEqual([{ position: 1 }]);
});

it("moves the first row to the end when no query has put them in an order, so that a test notices a forgotten one, also of a list with the newest first", async () => {
  await addShow("rows");
  for (const number of [1, 2, 3]) await fresh.database.orm.tickets.Sale.create(saleRow(`row-${number}`, "rows"));
  const rows = fresh.database.orm.tickets.Sale.where({ showId: "rows" });
  const builder = fresh.database.sql.tickets.Sale.as("sale").select((field) => ({ id: field.sale.id })).where((field, is) => is.eq(field.sale.showId, "rows")).build();
  const idsOf = (found: readonly { readonly id: string }[]) => found.map(({ id }) => id);
  expect(idsOf(await rows.all())).toEqual(["row-2", "row-3", "row-1"]);
  expect(idsOf(await fresh.database.query(builder))).toEqual(["row-2", "row-3", "row-1"]);
  expect(idsOf(await fresh.database.transaction((transaction) => transaction.orm.tickets.Sale.where({ showId: "rows" }).all()))).toEqual(["row-2", "row-3", "row-1"]);
  expect(idsOf(await rows.orderBy((sale) => sale.id.asc()).all())).toEqual(["row-1", "row-2", "row-3"]);
});

it("lists the sales of a show with its title, and tells an unknown show from one without sales", async () => {
  await addShow("listed");
  await addShow("quiet");
  await fresh.database.orm.tickets.Sale.create(saleRow("listed-sale", "listed"));
  const lists = prismaSaleLists(fresh.database);
  expect(await lists.salesOfShow("listed")).toEqual([{ saleId: "listed-sale", showTitle: "The listed", buyerId: "ann", status: "paying" }]);
  expect(await lists.salesOfShow("quiet")).toEqual([]);
  expect(await lists.salesOfShow("nobody")).toBeNull();
});

it("keeps an amount of money that needs more than 32 bits", async () => {
  await addShow("dear", 5, 3_000_000_000);
  expect(await ticketsOn(fresh.database).door.buySeat({ buyerId: "ann", showId: "dear" })).toMatchObject({ value: { priceSatang: 3_000_000_000 } });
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
  for (const [id, priceSatang] of [["cheap", 1], ["best", 3], ["middle", 2]] as const) await fresh.database.orm.tickets.Sale.create({ ...saleRow(id, "ranked"), buyerId: id, priceSatang });
  const ranked = await rankedSales(fresh.database, "ranked");
  expect([...ranked].sort((one, other) => one.place - other.place)).toEqual([{ saleId: "best", place: 1 }, { saleId: "middle", place: 2 }, { saleId: "cheap", place: 3 }]);
});
