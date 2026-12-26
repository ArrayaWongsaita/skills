import type { Identifier } from "#shared/identifier";

export type CustomerId = Identifier<"Customer">;
export type Customer = { readonly id: CustomerId; readonly name: string; readonly phone: string; readonly email: string };
