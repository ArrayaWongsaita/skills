import type { DeclinedSale, PaidSale, PayingSale } from "./sale.entity";

const sale = { id: "sale-1", showId: "opera", buyerId: "ann", priceSatang: 5000 };

export const paying: PayingSale = { ...sale, status: "paying" };
export const paid: PaidSale = { ...sale, status: "paid", receipt: "r-1" };
export const declined: DeclinedSale = { ...sale, status: "declined" };
