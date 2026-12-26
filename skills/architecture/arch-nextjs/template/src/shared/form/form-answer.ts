import type { $ZodError } from "zod/v4/core";
import type { Result } from "#shared/result";

/** What the action of a form gives back. When all went well it gives nothing, or it redirects. */
export type FormAnswer = { readonly fieldErrors: Readonly<Record<string, string>>; readonly formError?: string } | undefined;

type AnyUseCase = (request: never) => Promise<Result<unknown, string>>;
type ReasonOf<UseCase extends AnyUseCase> = Extract<Awaited<ReturnType<UseCase>>, { readonly accepted: false }>["reason"];

/** `purpose`, and `parts.*.count` for a field in one of the rows of `parts`. */
type FieldOf<Values> = { [Name in keyof Values & string]: Values[Name] extends readonly (infer Row)[] ? Name | `${Name}.*.${keyof Row & string}` : Name }[keyof Values & string];

/** The words for every reason that the use case can refuse with, and the field where they stand. Without a field they stand above the button. */
export type RefusalWords<UseCase extends AnyUseCase, Values = object> = Readonly<Record<ReasonOf<UseCase>, { readonly field?: FieldOf<Values>; readonly says: string }>>;

/** The first message for each field, in the order of the fields. */
export function refusedBySchema({ issues }: $ZodError): FormAnswer {
  const fieldErrors: Record<string, string> = {};
  for (const { path, message } of issues) fieldErrors[path.join(".")] ??= message;
  return { fieldErrors };
}

/** All that was refused, for a place that has no fields, such as a single button. */
export function messageOf(answer: FormAnswer): string | undefined {
  return answer && (answer.formError ?? Object.values(answer.fieldErrors).join(". "));
}

/** `place` is the number of the row, from 0, for words that stand at `parts.*.count`. */
export function refusedWith({ field, says }: { readonly field?: string; readonly says: string }, place: string | number = "*"): FormAnswer {
  if (field) return { fieldErrors: { [field.replace("*", String(place))]: says } };
  return { fieldErrors: {}, formError: says };
}
