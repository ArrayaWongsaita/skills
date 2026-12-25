import type { Identifier } from "#shared/identifier";

export type Ids = { next<Name extends string>(): Identifier<Name> };
export type DomainEvent = { readonly type: string };
