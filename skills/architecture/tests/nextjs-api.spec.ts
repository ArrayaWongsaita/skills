// `apiAt` of arch-nextjs with the API of its reference, against a small server. Run by test_nextjs.py.
import type { IncomingMessage } from "node:http";
import { expect, it, vi } from "vitest";
import { z } from "zod";
import { apiAt } from "#shared/nextjs-responses";
import { loansApi } from "../src/api/loans.api";
import { otherProgram } from "./nextjs-other-program";

vi.mock("server-only", () => ({}));

const loan = { loanId: "l-1", equipmentName: "Drill", until: "2026-03-09", status: "open" };
const asked = { equipmentId: "drill", from: "2026-03-08", until: "2026-03-09" };

type Settings = Partial<Parameters<typeof apiAt>[0]>;

/** The API answers every request with the same status and body. */
async function apiThatSays(status: number, body: unknown, settings: Settings = {}) {
  const seen: IncomingMessage[] = [];
  const address = await otherProgram((request, response) => (seen.push(request), response.writeHead(status).end(typeof body === "string" ? body : JSON.stringify(body))));
  const headers = vi.fn(async () => ({ authorization: "Bearer t-1" }));
  return { seen, headers, api: loansApi(apiAt({ address, headers, ...settings })) };
}

it("gives the answer itself, and with refuses a Result", async () => {
  const list = await apiThatSays(200, [{ ...loan, owner: "is left out" }]);
  expect(await list.api.listLoans()).toEqual([loan]);
  const one = await apiThatSays(201, loan);
  expect(await one.api.borrowEquipment(asked)).toEqual({ accepted: true, value: loan });
});

it("breaks at an answer of another shape, and says at which request", async () => {
  const { api } = await apiThatSays(200, [{ ...loan, status: "lost" }]);
  await expect(api.listLoans()).rejects.toThrow('"GET /loans" answered 200, but not what `gives` says');
});

it("refuses with a reason that is listed, and breaks at every other", async () => {
  const taken = { reason: "equipment-is-taken", until: "2026-03-09" };
  const { api } = await apiThatSays(409, taken);
  expect(await api.borrowEquipment(asked)).toEqual({ accepted: false, reason: "equipment-is-taken", details: { until: "2026-03-09" } });
  await expect(api.extendLoan({ loanId: "l-1", until: "2026-03-12" })).rejects.toThrow('"PUT /loans/:loanId/until" answered 409 equipment-is-taken');
});

it.each([{ message: "Already lent" }, "Already lent", ""])("makes a reason of a refusal that says none: %j", async (body) => {
  const { api } = await apiThatSays(409, body, { reasonOf: ({ status }) => (status === 409 ? "equipment-is-taken" : "") });
  expect(await api.borrowEquipment(asked)).toMatchObject({ accepted: false, reason: "equipment-is-taken" });
});

it("tells reasonOf which request was refused, because the same status means something else at another one", async () => {
  const reasonOf = vi.fn(({ route }: { readonly route: string }) => (route === "POST /loans" ? "equipment-is-taken" : "period-is-too-long"));
  const { api } = await apiThatSays(409, "Conflict", { reasonOf });
  expect(await api.borrowEquipment(asked)).toMatchObject({ reason: "equipment-is-taken" });
  expect(await api.extendLoan({ loanId: "l-1", until: "2026-03-12" })).toMatchObject({ reason: "period-is-too-long" });
});

it("writes an id so that it cannot lead to another address", async () => {
  const { api, seen } = await apiThatSays(200, loan);
  await api.extendLoan({ loanId: "../users/1", until: "2026-03-12" });
  expect(seen.map(({ method, url }) => `${method} ${url}`)).toEqual(["PUT /loans/..%2Fusers%2F1/until"]);
  await expect(api.extendLoan({ loanId: "..", until: "2026-03-12" })).rejects.toThrow('cannot have the loanId ".."');
});

it("keeps what the address says behind the question mark, and writes a value so that it stays one", async () => {
  const seen: (string | undefined)[] = [];
  const address = await otherProgram((request, response) => (seen.push(request.url), response.end('"l-1"')));
  const ask = apiAt({ address, headers: async () => ({}) });
  await ask("GET /loans?status=open", { gives: z.string() });
  await ask("GET /loans?status=open", { gives: z.string(), query: { words: "a&b=c" } });
  expect(seen).toEqual(["/loans?status=open", "/loans?status=open&words=a%26b%3Dc"]);
});

it("asks for every request who it is", async () => {
  const { api, seen, headers } = await apiThatSays(200, []);
  for (let round = 0; round < 3; round++) await api.listLoans();
  expect(headers).toHaveBeenCalledTimes(3);
  expect(seen.map((request) => request.headers.authorization)).toEqual(["Bearer t-1", "Bearer t-1", "Bearer t-1"]);
});

it("does not wait for ever, and says for what it waited", async () => {
  const address = await otherProgram(() => undefined);
  const { listLoans } = loansApi(apiAt({ address, headers: async () => ({}), mostMilliseconds: 50 }));
  await expect(listLoans()).rejects.toThrow('"GET /loans" gave no answer within 50 ms');
}, 1000);
