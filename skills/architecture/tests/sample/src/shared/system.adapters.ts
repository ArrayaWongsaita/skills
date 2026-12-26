import { randomUUID } from "node:crypto";
import type { Identifier } from "#shared/identifier";
import type { Ids } from "#shared/shared.ports";

export const randomIds: Ids = { next: <Name extends string>() => randomUUID() as string as Identifier<Name> };
