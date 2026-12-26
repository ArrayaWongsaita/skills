import "server-only";
import type { z } from "zod";
import { isMissing } from "#shared/words";
import { refusedBySchema, refusedWith, type FormAnswer } from "./form-answer";
import { SENTENCES } from "./sentences";

type Action<Schema extends z.ZodType> = (values: z.input<Schema>) => Promise<FormAnswer>;

/** A Server Action that everybody may call, such as signing up. What comes from the browser is checked first. */
export function openAction<Schema extends z.ZodType>(schema: Schema, act: (asked: z.output<Schema>) => Promise<FormAnswer>): Action<Schema> {
  return async (values) => {
    const asked = schema.safeParse(values);
    return asked.success ? act(asked.data) : refusedBySchema(asked.error);
  };
}

/** Makes the `signedInAction` of the host, which knows who is signed in. */
export function actionFor<Person>(whoIsSignedIn: () => Promise<Person | null>) {
  return <Schema extends z.ZodType>(schema: Schema, act: (asked: z.output<Schema>, person: Person) => Promise<FormAnswer>): Action<Schema> => {
    return async (values) => {
      const person = await whoIsSignedIn();
      if (isMissing(person)) return refusedWith({ says: SENTENCES.signInFirst });
      return openAction(schema, (asked) => act(asked, person))(values);
    };
  };
}
