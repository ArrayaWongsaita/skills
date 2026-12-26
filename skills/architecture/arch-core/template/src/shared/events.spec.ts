import { expect, it } from "vitest";
import { tell, type ListenersOf } from "#shared/events";

type Placed = { readonly name: "order-placed"; readonly orderId: string };
type Cancelled = { readonly name: "order-cancelled"; readonly reason: string };

const placed = (orderId: string): Placed => ({ name: "order-placed", orderId });

it("tells every event in its order, to each listener on the line with its name", async () => {
  const heard: string[] = [];
  const listeners: ListenersOf<Placed | Cancelled> = {
    "order-placed": [async ({ orderId }) => void heard.push(`first ${orderId}`), async ({ orderId }) => void heard.push(`second ${orderId}`)],
    "order-cancelled": [async ({ reason }) => void heard.push(reason)],
  };
  await tell(listeners, [placed("o-1"), { name: "order-cancelled", reason: "too late" }, placed("o-2")]);
  expect(heard).toEqual(["first o-1", "second o-1", "too late", "first o-2", "second o-2"]);
});

it("breaks with a listener that breaks, so that nothing is stored", async () => {
  const listeners: ListenersOf<Placed> = { "order-placed": [() => Promise.reject(new Error("the disk is full"))] };
  await expect(tell(listeners, [placed("o-1")])).rejects.toThrow("the disk is full");
});
