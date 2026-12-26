import { accept, reject, type Accepted, type Rejected } from "./result";

/**
 * Asks a service outside the program. When it breaks or takes too long, nobody knows what it has done: the answer is
 * "no-answer", and the log has the cause beside what was asked, such as "charge sale-1".
 */
export async function askOutside<Answer>(what: string, ask: (signal: AbortSignal) => Promise<Answer>, mostMilliseconds = 10_000): Promise<Accepted<Answer> | Rejected<"no-answer">> {
  const limit = AbortSignal.timeout(mostMilliseconds);
  try {
    return accept(await Promise.race([ask(limit), endOf(limit)]));
  } catch (error) {
    console.error(`No answer to "${what}"`, error);
    return reject("no-answer");
  }
}

function endOf(limit: AbortSignal): Promise<never> {
  return new Promise((_, fail) => limit.addEventListener("abort", () => fail(limit.reason), { once: true }));
}
