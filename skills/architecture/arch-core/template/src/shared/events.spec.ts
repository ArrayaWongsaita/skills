import { describe, expect, it } from "vitest";
import { tell, type ListenersOf } from "#shared/events";
import { accept, reject } from "#shared/result";

type Placed = { readonly name: "order-placed"; readonly orderId: string };
type Cancelled = { readonly name: "order-cancelled"; readonly reason: string };

const placed: Placed = { name: "order-placed", orderId: "o-1" };
const answering = (answer: unknown): ListenersOf<Placed> => ({ "order-placed": async () => answer });

describe("tell", () => {
  it("gives an event to the line with its name", async () => {
    const heard: string[] = [];
    const listeners: ListenersOf<Placed | Cancelled> = {
      "order-placed": async ({ orderId }) => heard.push(orderId),
      "order-cancelled": async ({ reason }) => heard.push(reason),
    };
    await tell<Placed | Cancelled>(listeners, { name: "order-cancelled", reason: "too late" });
    await tell<Placed | Cancelled>(listeners, placed);
    expect(heard).toEqual(["too late", "o-1"]);
  });

  it("throws when an answer is a refusal, also when it is one of several", async () => {
    await expect(tell(answering(reject("is-full")), placed)).rejects.toThrow("order-placed was refused: is-full");
    await expect(tell(answering([accept(1), reject("is-full")]), placed)).rejects.toThrow("order-placed was refused: is-full");
  });

  it("is content with every other answer", async () => {
    for (const answer of [undefined, null, 7, accept(1), [], { accepted: false }]) await expect(tell(answering(answer), placed)).resolves.toBeUndefined();
  });
});
