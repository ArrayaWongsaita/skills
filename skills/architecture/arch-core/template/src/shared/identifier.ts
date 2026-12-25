import { isBlank } from "#shared/words";

export type Identifier<Name extends string> = string & { readonly identifies: Name };

export function identifierFrom<Name extends string>(text: string): Identifier<Name> | null {
  if (isBlank(text)) return null;
  return text as Identifier<Name>;
}
