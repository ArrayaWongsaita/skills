import { randomUUID } from "node:crypto";
import type { Identifier } from "./identifier";

export const randomIdentifier = <Name extends string>() => randomUUID() as string as Identifier<Name>;
