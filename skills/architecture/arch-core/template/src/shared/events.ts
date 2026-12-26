type Named = { readonly name: string };

/** What follows from each kind of event, in the order of the list. A kind without a line does not compile, and neither does a listener that can refuse: nobody hears it. */
export type ListenersOf<Event extends Named> = {
  readonly [Name in Event["name"]]: readonly ((event: Extract<Event, { readonly name: Name }>) => Promise<void>)[];
};

/** Tells the listeners what has happened, one after another. A store calls this in the transaction of the change: when a listener breaks, nothing of the change is stored. */
export async function tell<Event extends Named>(listeners: ListenersOf<Event>, events: readonly Event[]): Promise<void> {
  for (const event of events) {
    for (const listener of listeners[event.name as Event["name"]] as readonly ((event: Event) => Promise<void>)[]) await listener(event);
  }
}
