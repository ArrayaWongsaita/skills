import type { DatabaseSync } from "node:sqlite";
import { moneyFromSatang } from "#shared/money.value";
import type { Orders } from "../../application/ordering.ports";
import type { OrderId } from "../../domain/order.entity";
import type { Quantity } from "../../domain/quantity.value";

export function filedbOrders(database: DatabaseSync): Orders {
  database.exec("create table if not exists orders (id text primary key, product_id text, quantity integer, total integer)");
  return {
    async findById(orderId) {
      const row = database.prepare("select * from orders where id = ?").get(orderId);
      if (row === undefined) return null;
      return { id: String(row.id) as OrderId, productId: String(row.product_id), quantity: Number(row.quantity) as Quantity, total: moneyFromSatang(Number(row.total)) };
    },
    async save(order) {
      database.prepare("insert or replace into orders values (?, ?, ?, ?)").run(order.id, order.productId, order.quantity, order.total.satang);
    },
  };
}
