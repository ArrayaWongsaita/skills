import { orderPage } from "#modules/ordering/presentation/web/order.page";

export const page = orderPage({ order: { id: "o1", productId: "book", quantity: 2, totalSatang: 3000 } });
