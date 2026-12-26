# Raw SQL

Raw SQL is not checked by anyone: a wrong type gives a wrong value or `null`, without an error. So the adapter declares the columns and Zod checks every row (`pnpm add zod`). Values go in as `${value}`, never into the text. A JSON column is checked the same way.

```typescript
const RankedSale = z.object({ saleId: z.string(), place: z.coerce.number().int() });

const ranked = database.raw.sql`
  select "id" as "saleId", rank() over (order by "priceSatang" desc) as place
  from "tickets"."Sale" where "showId" = ${showId}`
  .returnsRow({ saleId: "pg/text@1", place: "pg/int8@1" })
  .build();
return z.array(RankedSale).parse(await database.query(ranked));
```
