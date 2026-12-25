import type { Rejected } from "./result";

type Named = { readonly name: string };

/** What the program does for each kind of event, by the name of the event. A kind without a line does not compile. */
export type ListenersOf<Event extends Named> = {
  readonly [Name in Event["name"]]: (event: Extract<Event, { readonly name: Name }>) => Promise<unknown>;
};

/** Throws when a listener answers with a refusal, so that the event stays and goes out again. `Promise.all` gives several answers. */
export async function tell<Event extends Named>(listeners: ListenersOf<Event>, event: Event): Promise<void> {
  const listener = listeners[event.name as Event["name"]] as (event: Event) => Promise<unknown>;
  for (const answer of [await listener(event)].flat()) {
    if (isRefusal(answer)) throw new Error(`${event.name} was refused: ${answer.reason}`);
  }
}

function isRefusal(answer: unknown): answer is Rejected<string> {
  return typeof answer === "object" && answer !== null && "accepted" in answer && answer.accepted === false && "reason" in answer;
}
