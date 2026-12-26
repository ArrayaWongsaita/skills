import { unstable_rethrow as letNextHandleItsOwn } from "next/navigation";
import type { FormAnswer } from "./form-answer";
import { SENTENCES } from "./sentences";

/** Calls a Server Action. When the server cannot be reached or breaks, that is an answer too, so that nothing that was typed is lost. */
export async function answerOf(call: () => Promise<FormAnswer>): Promise<FormAnswer> {
  try {
    return await call();
  } catch (error) {
    letNextHandleItsOwn(error);
    return { fieldErrors: {}, formError: SENTENCES.actionFailed };
  }
}
