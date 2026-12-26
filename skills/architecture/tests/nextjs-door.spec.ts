// The door over HTTP of arch-nextjs, in front of a server of arch-nestjs. Run by test_nextjs.py.
import { Logger } from "@nestjs/common";
import { beforeEach, expect, it, vi } from "vitest";
import { createLendingModules, openLendingStores, type LendingModules } from "#hosts/lending.modules";
import { runLendingDesk } from "#hosts/nestjs-lending.host";
import type { EquipmentModule } from "#modules/equipment/equipment.public-api";
import { equipmentRoutes } from "#modules/equipment/presentation/http/equipment.http";
import type { LoansModule } from "#modules/loans/loans.public-api";
import { loansRoutes } from "#modules/loans/presentation/http/loans.http";
import { doorOverHttp } from "#shared/nextjs-responses";
import { otherProgram, stopAfterTheTest } from "./nextjs-other-program";

vi.mock("server-only", () => ({}));
beforeEach(() => Logger.overrideLogger(false));

const day = (fromToday: number) => new Date(Date.now() + fromToday * 86_400_000).toISOString().slice(0, 10);

function newDesk(): LendingModules {
  let count = 0;
  const nextId = () => `id-${++count}`;
  return createLendingModules(openLendingStores(), { nextEquipmentId: nextId, nextLoanId: nextId });
}

function loansAt(address: string, { person = "ann", mostMilliseconds }: { person?: string; mostMilliseconds?: number } = {}) {
  return doorOverHttp<LoansModule>()(loansRoutes, { address, mostMilliseconds, headers: async () => ({ cookie: `session=token-of-${person}` }) });
}

it("answers every request as the module itself does", async () => {
  const { url } = stopAfterTheTest(await runLendingDesk(newDesk()));
  const overHttp = { loans: loansAt(url), equipment: doorOverHttp<EquipmentModule>()(equipmentRoutes, { address: url, headers: async () => ({ cookie: "session=token-of-ann" }) }) };
  const direct = newDesk();

  const borrowerId = "ann";
  const shelf = { borrowerId, equipmentId: "drill", from: day(1), until: day(3), purpose: "ชั้นวาง" };
  const saw = { name: "Saw & co", kind: "tool", dailyFeeSatang: 900, note: "" };
  const requests: [says: string, ask: (desk: typeof overHttp) => Promise<unknown>][] = [
    ["a list", ({ loans }) => loans.listLoans({ borrowerId })],
    ["accepted", ({ loans }) => loans.borrowEquipment(shelf)],
    ["equipment-is-taken", ({ loans }) => loans.borrowEquipment(shelf)],
    ["purpose-is-blank", ({ loans }) => loans.borrowEquipment({ ...shelf, purpose: " " })],
    ["period-is-too-long", ({ loans }) => loans.borrowEquipment({ ...shelf, until: day(20) })],
    ["a list", ({ loans }) => loans.listLoans({ borrowerId })],
    ["loan-is-unknown", ({ loans }) => loans.giveBackLoan({ borrowerId, loanId: "a/b?c=ü" })],
    ["accepted", ({ loans }) => loans.giveBackLoan({ borrowerId, loanId: "id-1" })],
    ["loan-is-over", ({ loans }) => loans.giveBackLoan({ borrowerId, loanId: "id-1" })],
    ["a list", ({ equipment }) => equipment.listEquipment({ words: "r", kind: "sound" })],
    ["accepted", ({ equipment }) => equipment.addEquipment(saw)],
    ["fee-is-invalid", ({ equipment }) => equipment.addEquipment({ ...saw, name: "Axe", dailyFeeSatang: Number.NaN })],
    ["a list", ({ equipment }) => equipment.listEquipment({ words: "saw & c", kind: "" })],
    ["equipment-is-unknown", ({ equipment }) => equipment.showEquipment({ equipmentId: "nothing" })],
  ];
  const said = [];
  for (const [, ask] of requests) {
    const answer = await ask(overHttp);
    expect(answer).toEqual(await ask(direct));
    said.push(Array.isArray(answer) ? "a list" : ((answer as { reason?: string }).reason ?? "accepted"));
  }
  expect(said).toEqual(requests.map(([says]) => says));
});

it("breaks when the server does not know who asks", async () => {
  const { url } = stopAfterTheTest(await runLendingDesk(newDesk()));
  const { listLoans } = doorOverHttp<LoansModule>()(loansRoutes, { address: url, headers: async () => ({}) });
  await expect(listLoans({ borrowerId: "ann" })).rejects.toThrow('"GET /loans" answered 401 not-signed-in');
});

it("does not ask who it is for a route that is open to everyone, so that the answer can be kept for everyone", async () => {
  const { url } = stopAfterTheTest(await runLendingDesk(newDesk()));
  const headers = vi.fn(async () => ({}));
  const { showEquipment, retireEquipment } = doorOverHttp<EquipmentModule>()(equipmentRoutes, { address: url, headers });
  expect(await showEquipment({ equipmentId: "drill" })).toMatchObject({ value: { name: "Drill" } });
  expect(headers).not.toHaveBeenCalled();
  await expect(retireEquipment({ equipmentId: "drill" })).rejects.toThrow("401");
  expect(headers).toHaveBeenCalledOnce();
});

it("gives nothing for an answer without a body, as a function that returns nothing", async () => {
  const address = await otherProgram((_, response) => response.writeHead(204).end());
  expect(await loansAt(address).listLoans({ borrowerId: "ann" })).toBeUndefined();
  expect(await loansAt(address).giveBackLoan({ borrowerId: "ann", loanId: "l-1" })).toEqual({ accepted: true, value: undefined });
});

it("does not wait for ever, and says for what it waited", async () => {
  const address = await otherProgram(() => undefined);
  await expect(loansAt(address, { mostMilliseconds: 50 }).listLoans({ borrowerId: "ann" })).rejects.toThrow('"GET /loans" gave no answer within 50 ms');
}, 1000);

it.each([200, 502])("breaks at a page of HTML with the status %i", async (status) => {
  const address = await otherProgram((_, response) => response.writeHead(status, { "content-type": "text/html" }).end("<h1>Try later</h1>"));
  await expect(loansAt(address).listLoans({ borrowerId: "ann" })).rejects.toThrow(`"GET /loans" answered ${status} "<h1>Try later</h1>"`);
});

it("keeps the path that belongs to the address", async () => {
  const seen: (string | undefined)[] = [];
  const address = await otherProgram(({ url }, response) => (seen.push(url), response.end("[]")));
  await loansAt(`${address}/v1`).listLoans({ borrowerId: "ann" });
  await loansAt(`${address}/v1/`).listLoans({ borrowerId: "ann" });
  expect(seen).toEqual(["/v1/loans", "/v1/loans"]);
});

it.each(["", ".", ".."])('does not send the id "%s", which would lead to another address', async (loanId) => {
  const seen = vi.fn();
  const address = await otherProgram((request, response) => (seen(request.url), response.end("{}")));
  await expect(loansAt(address).giveBackLoan({ borrowerId: "ann", loanId })).rejects.toThrow(`"/loans/:loanId/return" cannot have the loanId "${loanId}"`);
  expect(seen).not.toHaveBeenCalled();
});
