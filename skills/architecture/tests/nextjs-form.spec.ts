import { expect, it, vi } from "vitest";
import { z } from "zod";
import { actionFor, openAction } from "#shared/form/action";

vi.mock("server-only", () => ({}));

const schema = z.object({
  name: z.string().min(1, "Give it a name").regex(/^\w+$/, "Only letters"),
  rows: z.array(z.object({ count: z.string().regex(/^\d+$/, "A number").transform(Number) })),
});

it("checks on the server what a browser sent, and says the first message of each field in their order", async () => {
  const act = vi.fn();
  const answer = await openAction(schema, act)({ name: "", rows: [{ count: "1" }, { count: "one" }] });
  expect(Object.entries(answer?.fieldErrors ?? {})).toEqual([
    ["name", "Give it a name"],
    ["rows.1.count", "A number"],
  ]);
  expect(act).not.toHaveBeenCalled();
});

it("hands over what the schema made of it, and who is signed in", async () => {
  const act = vi.fn();
  await actionFor(async () => "ann")(schema, act)({ name: "Fan", rows: [{ count: "2" }] });
  expect(act).toHaveBeenCalledWith({ name: "Fan", rows: [{ count: 2 }] }, "ann");
});

it("tells nobody who is not signed in what is wrong with the values", async () => {
  const act = vi.fn();
  const answer = await actionFor(async () => null)(schema, act)({ name: "", rows: [] });
  expect(answer).toEqual({ fieldErrors: {}, formError: "Sign in first." });
  expect(act).not.toHaveBeenCalled();
});
