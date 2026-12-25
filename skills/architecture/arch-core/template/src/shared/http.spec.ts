import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { afterEach, describe, expect, it } from "vitest";
import {
  answerTo,
  askApi,
  faultsOf,
  fields,
  fieldsOf,
  fromBody,
  fromPath,
  fromQuery,
  fromSignIn,
  listOf,
  number,
  numberFrom,
  optional,
  orNone,
  notSignedIn,
  refusalBody,
  requestFrom,
  text,
  textFrom,
  yesOrNo,
  type RoutesOf,
} from "#shared/http";
import { accept, reject, type Result } from "#shared/result";

const running: Array<{ close(): void }> = [];
afterEach(() => running.splice(0).forEach((server) => server.close()));

async function apiThatAnswers(status: number, body: string): Promise<string> {
  const server = createServer((_request, response) => response.writeHead(status).end(body));
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  running.push(server);
  return `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
}

describe("reading a request body", () => {
  it("finds no fields in a missing body", () => {
    expect([fieldsOf(undefined), fieldsOf(null)]).toEqual([{}, {}]);
  });

  it("keeps a field of the right type and refuses to guess the others", () => {
    expect([textFrom("a"), textFrom(undefined), textFrom({}), textFrom(5)]).toEqual(["a", "", "", ""]);
    expect([numberFrom(0), numberFrom(null), numberFrom("2"), numberFrom(true)]).toEqual([0, NaN, NaN, NaN]);
  });
});

describe("reading one field", () => {
  it("gives a value that the domain refuses when a field of a body does not fit", () => {
    expect(["a", undefined, null, 5].map(text.inBody)).toEqual(["a", "", "", ""]);
    expect([0, undefined, null, "2"].map(number.inBody)).toEqual([0, NaN, NaN, NaN]);
    expect([true, false, "true", undefined].map(yesOrNo.inBody)).toEqual([true, false, false, false]);
  });

  it("reads the text of an address, and never takes a blank or repeated number for 0", () => {
    expect(["20", "-1.5", "0"].map(number.inAddress)).toEqual([20, -1.5, 0]);
    expect(["", " ", "2x", "0x10", "Infinity", ["1", "2"], undefined].map(number.inAddress)).toEqual([NaN, NaN, NaN, NaN, NaN, NaN, NaN]);
    expect(["true", "false", "1", undefined].map(yesOrNo.inAddress)).toEqual([true, false, false, false]);
    expect(["a", ["a", "b"], undefined].map(listOf(text).inAddress)).toEqual([["a"], ["a", "b"], [""]]);
    expect(["3", undefined].map(optional(number).inAddress)).toEqual([3, undefined]);
  });

  it("keeps a missing field and null apart", () => {
    expect([undefined, null, 3, "3"].map(optional(orNone(number)).inBody)).toEqual([undefined, null, 3, NaN]);
    expect(optional(text).inBody(null)).toBe("");
  });

  it("reads a list of fields, and gives one unreadable item for what is not a list", () => {
    const lines = listOf(fields<{ productId: string; quantity: number }>({ productId: text, quantity: number }));
    const unreadable = { productId: "", quantity: NaN };
    expect(lines.inBody([{ productId: "tea", quantity: 2, price: 0 }, null, "tea"])).toEqual([{ productId: "tea", quantity: 2 }, unreadable, unreadable]);
    expect(lines.inBody([])).toEqual([]);
    expect([undefined, null, "tea", {}].map(lines.inBody)).toEqual([[unreadable], [unreadable], [unreadable], [unreadable]]);
  });

  it("does not find what every object or text has by itself", () => {
    const inherited = fields<{ constructor?: string; length?: number }>({ constructor: optional(text), length: optional(number) } as never);
    expect([{}, "abc"].map(inherited.inBody)).toStrictEqual([{}, {}]);
  });
});

type Sale = { readonly saleId: string };
type Tickets = {
  buySeat(request: { readonly buyerId: string; readonly showId: string; readonly note?: string }): Promise<Result<Sale, "sold-out" | "show-is-unknown">>;
  showSale(request: { readonly buyerId: string; readonly saleId: string }): Promise<Result<Sale, "sale-is-unknown">>;
  cancelSale(request: { readonly buyerId: string; readonly saleId: string }): Promise<Result<void, "sale-is-unknown">>;
  listShows(request: { readonly page: number; readonly tags: readonly string[] }): Promise<readonly string[]>;
  showInvitation(): Promise<{ readonly accepted: boolean }>;
};

const ticketsRoutes = {
  buySeat: {
    route: "POST /sales",
    takes: { buyerId: fromSignIn, showId: fromBody(text), note: fromBody(optional(text)) },
    refuses: { "sold-out": 409, "show-is-unknown": 404 },
  },
  showSale: { route: "GET /sales/:saleId", takes: { buyerId: fromSignIn, saleId: fromPath }, refuses: { "sale-is-unknown": 404 } },
  cancelSale: { route: "DELETE /sales/:saleId", takes: { buyerId: fromSignIn, saleId: fromPath }, refuses: { "sale-is-unknown": 404 } },
  listShows: { route: "GET /shows", openTo: "everyone", takes: { page: fromQuery(number), tags: fromQuery(listOf(text)) }, refuses: "nothing" },
  showInvitation: { route: "GET /invitation", openTo: "everyone who is signed in", takes: "nothing", refuses: "nothing" },
} satisfies RoutesOf<Tickets>;

describe("a route table", () => {
  const asked = { signedInId: "ann", path: {}, query: {}, body: {} };

  it("takes each field from its own place, and who asks only from the sign-in", () => {
    const body = { showId: "hamlet", buyerId: "eve", price: 0 };
    expect(requestFrom(ticketsRoutes.buySeat, { ...asked, body, query: { showId: "lear", buyerId: "eve" }, path: { buyerId: "eve" } })).toStrictEqual({ buyerId: "ann", showId: "hamlet" });
    expect(requestFrom(ticketsRoutes.showSale, { ...asked, path: { saleId: "s1" }, body: { saleId: "s2" } })).toStrictEqual({ buyerId: "ann", saleId: "s1" });
    expect(requestFrom(ticketsRoutes.listShows, { ...asked, query: { page: "2", tags: "new" } })).toStrictEqual({ page: 2, tags: ["new"] });
    expect(requestFrom(ticketsRoutes.showInvitation, asked)).toStrictEqual({});
  });

  it("answers a success by its method, and with 204 when there is nothing to say", () => {
    expect(answerTo(ticketsRoutes.buySeat, accept({ saleId: "s1" }))).toEqual({ status: 201, body: { saleId: "s1" } });
    expect(answerTo(ticketsRoutes.showSale, accept({ saleId: "s1" }))).toEqual({ status: 200, body: { saleId: "s1" } });
    expect(answerTo(ticketsRoutes.cancelSale, accept(undefined))).toEqual({ status: 204 });
  });

  it("answers a refusal with its status, its reason and its details", () => {
    expect(answerTo(ticketsRoutes.buySeat, reject("sold-out", { seats: 0 }))).toEqual({ status: 409, body: { reason: "sold-out", seats: 0 } });
  });

  it("hands on a plain answer, also one with a field named accepted", () => {
    expect(answerTo(ticketsRoutes.listShows, [])).toEqual({ status: 200, body: [] });
    expect(answerTo(ticketsRoutes.showInvitation, { accepted: false })).toEqual({ status: 200, body: { accepted: false } });
  });

  it("throws for a refusal that has no status", () => {
    expect(() => answerTo(ticketsRoutes.buySeat, reject("on-fire"))).toThrow('"POST /sales" has no status for "on-fire"');
    expect(() => answerTo(ticketsRoutes.buySeat, reject("constructor"))).toThrow('has no status for "constructor"');
  });

  it("finds nothing wrong with a right table", () => {
    expect(faultsOf(ticketsRoutes)).toEqual([]);
  });

  it("says what is wrong with a table that compiles", () => {
    const { showSale, listShows, buySeat } = ticketsRoutes;
    expect(faultsOf({ showSale: { ...showSale, route: "GET /sales/:id" } })).toEqual([
      'showSale: saleId comes from the path, but "/sales/:id" has no :saleId',
      'showSale: nothing takes :id of "/sales/:id"',
    ]);
    expect(faultsOf({ listShows: { ...listShows, takes: { page: fromBody(number), tags: fromQuery(listOf(text)) } } })).toEqual(["listShows: page comes from the body, but a GET has none"]);
    expect(faultsOf({ showSale: { ...showSale, openTo: "everyone" } })).toEqual(["showSale: buyerId comes from the sign-in, but the route is open to everyone"]);
    expect(faultsOf({ buySeat: { ...buySeat, takes: { ...buySeat.takes, buyerId: fromBody(text) } } })).toEqual(["buySeat: nothing says who asks. Take a field from the sign-in, or write openTo"]);
    expect(faultsOf({ showSale: { ...showSale, route: "GET /buyers/:saleId/sales/:saleId" } })).toEqual(['showSale: "/buyers/:saleId/sales/:saleId" has :saleId twice']);
    expect(faultsOf({ listShows: { ...listShows, route: "GET /shows?page=1" } })).toEqual(['listShows: "/shows?page=1" is an address without a question mark. Use fromQuery']);
    expect(faultsOf({ buySeat: { ...buySeat, refuses: { "sold-out": 409, "show-is-unknown": 500 } } })).toEqual(['buySeat: "show-is-unknown" has the status 500. A refusal has one from 400 to 499']);
    expect(faultsOf({ showSale, findSale: { ...showSale, route: "GET /sales/:id", takes: { buyerId: fromSignIn, id: fromPath } } })).toEqual(["findSale: showSale has the same address"]);
  });

  it("gives one answer to who is not signed in", () => {
    expect(notSignedIn).toEqual({ reason: "not-signed-in" });
  });
});

describe("asking a module over HTTP", () => {
  it("gives the accepted value, or nothing when the answer has no body", async () => {
    expect(await askApi("GET", await apiThatAnswers(200, '{"id":"o1"}'))).toEqual(accept({ id: "o1" }));
    expect(await askApi("PUT", await apiThatAnswers(204, ""))).toEqual(accept(undefined));
  });

  it("gives the refusal with its details", async () => {
    const refusal = reject("insufficient-stock", { available: 1 });
    expect(await askApi("POST", await apiThatAnswers(409, JSON.stringify(refusalBody(refusal))))).toEqual(refusal);
  });

  it("keeps the reason of a refusal that also has a detail named reason", () => {
    expect(refusalBody(reject("order-is-locked", { reason: "audit" }))).toEqual({ reason: "order-is-locked" });
  });

  it("throws, naming the address and the status, when the other side is broken or does not answer in JSON", async () => {
    await expect(askApi("GET", await apiThatAnswers(500, '{"reason":"something-broke"}'))).rejects.toThrow(/GET http.* answered 500/);
    await expect(askApi("GET", await apiThatAnswers(502, "<html>Bad gateway</html>"))).rejects.toThrow(/answered 502/);
    await expect(askApi("GET", await apiThatAnswers(200, "<html>Sign in</html>"))).rejects.toThrow(/answered 200/);
  });
});
