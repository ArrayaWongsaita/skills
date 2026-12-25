import type { Rejected } from "./result";

type Named = { readonly name: string };

/** What the program does for each kind of event, by the name of the event. A kind without a line does not compile. */
export type ListenersOf<Event extends Named> = {
  readonly [Name in Event["name"]]: (event: Extract<Event, { readonly name: Name }>) => Promise<unknown>;
};

/** The events that a store has saved together with the change that brought them, and that still have to go out. */
export type Outbox<Event> = {
  /** In the order in which they happened. */
  unpublishedEvents(): Promise<readonly StoredEvent<Event>[]>;
  markPublished(stored: StoredEvent<Event>): Promise<void>;
};
export type StoredEvent<Event> = { readonly position: number; readonly event: Event };

/** Sends every event that waits. One that fails stays, and so do all later ones. */
export async function publishEvents<Event extends Named>(outbox: Outbox<Event>, listeners: ListenersOf<Event>): Promise<void> {
  for (const stored of await outbox.unpublishedEvents()) {
    await tell(listeners, stored.event);
    await outbox.markPublished(stored);
  }
}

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
