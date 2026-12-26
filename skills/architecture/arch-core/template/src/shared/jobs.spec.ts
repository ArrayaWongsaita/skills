import { expect, it } from "vitest";
import { forEachInTurn } from "#shared/jobs";

it("does the work for every item, one after another, and tells at the end what failed", async () => {
  const done: number[] = [];
  let atOnce = 0;
  const work = async (item: number) => {
    expect((atOnce += 1)).toBe(1);
    await new Promise((resolve) => setTimeout(resolve, 1));
    atOnce -= 1;
    if (item === 1) throw new Error("item 1 is broken");
    done.push(item);
  };
  await expect(forEachInTurn([1, 2, 3], work)).rejects.toThrow(/1 of 3 failed.*item 1 is broken/s);
  expect(done).toEqual([2, 3]);
  await forEachInTurn([], work);
});
