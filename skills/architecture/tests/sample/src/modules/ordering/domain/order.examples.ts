import { moneyFromSatang } from "#shared/money.value";
import type { Order } from "./order.entity";
import type { Quantity } from "./quantity.value";

export const order: Order = { id: "o1", productId: "book", quantity: 2 as Quantity, total: moneyFromSatang(1000) };
