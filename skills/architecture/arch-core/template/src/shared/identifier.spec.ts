import { expect, it } from "vitest";
import { identifierFrom } from "#shared/identifier";

it("makes an identifier from text, and nothing from blank text", () => {
  expect(identifierFrom<"Customer">("c1")).toBe("c1");
  expect([identifierFrom<"Customer">(""), identifierFrom<"Customer">("  ")]).toEqual([null, null]);
});
