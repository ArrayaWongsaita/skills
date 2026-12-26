import { expect, it } from "vitest";
import { publishEvents, type ListenersOf, type Outbox } from "#shared/events";
import { accept, reject } from "#shared/result";

type Placed = { readonly name: "order-placed"; readonly orderId: string };
type Cancelled = { readonly name: "order-cancelled"; readonly reason: string };
type OrderEvent = Placed | Cancelled;

const placed = (orderId: string): Placed => ({ name: "order-placed", orderId });

function outboxWith(...events: readonly OrderEvent[]) {
  const waiting = events.map((event, index) => ({ position: index + 1, event }));
  const outbox: Outbox<OrderEvent> = {
    unpublishedEvents: async () => [...waiting],
    markPublished: async (stored) => void waiting.splice(waiting.findIndex(({ position }) => position === stored.position), 1),
  };
  return { outbox, left: () => waiting.map(({ position }) => position) };
}

const answering = (answer: (orderId: string) => unknown): ListenersOf<OrderEvent> => ({
  "order-placed": async ({ orderId }) => answer(orderId),
  "order-cancelled": async () => undefined,
});

it("sends every stored event once and in its order, each to the line with its name", async () => {
  const heard: string[] = [];
  const { outbox, left } = outboxWith(placed("o-1"), { name: "order-cancelled", reason: "too late" }, placed("o-2"));
  const listeners: ListenersOf<OrderEvent> = {
    "order-placed": async ({ orderId }) => heard.push(orderId),
    "order-cancelled": async ({ reason }) => heard.push(reason),
  };
  await publishEvents(outbox, listeners);
  await publishEvents(outbox, listeners);
  expect([heard, left()]).toEqual([["o-1", "too late", "o-2"], []]);
});

it.each([
  { when: "is refused", answer: reject("is-full") },
  { when: "is refused by one of several", answer: [accept(1), reject("is-full")] },
])("keeps an event that $when, and all later ones", async ({ answer }) => {
  const { outbox, left } = outboxWith(placed("o-1"), placed("o-2"), placed("o-3"));
  const full = answering((orderId) => (orderId === "o-2" ? answer : accept(1)));
  await expect(publishEvents(outbox, full)).rejects.toThrow("order-placed was refused: is-full");
  expect(left()).toEqual([2, 3]);
});

it.each([undefined, null, 7, accept(1), [], { accepted: false }].map((answer) => ({ answer })))("is content with the answer $answer", async ({ answer }) => {
  const { outbox, left } = outboxWith(placed("o-1"));
  await publishEvents(outbox, answering(() => answer));
  expect(left()).toEqual([]);
});
