// The test of section 5 of arch-nestjs/SKILL.md, on made-up routes. test_nestjs.py adds it below, and opens one hole at a time.
import { Logger } from "@nestjs/common";
import { expect, it } from "vitest";
import { createServer } from "#hosts/nestjs-server.host";
import { fromBody, fromPath, fromSignIn, text, type RoutesOf } from "#shared/http";
import { endpointsOf } from "#shared/nestjs-responses";
import { accept, reject, type Result } from "#shared/result";

const HOLE: string = "none";

type Mine = { readonly buyerId: string; readonly saleId: string };
type Answer = Promise<Result<unknown, "sale-is-unknown">>;
type Renamed = Promise<Result<unknown, "sale-is-unknown" | "name-is-missing">>;
type Tickets = { showSale(request: Mine): Answer; showSeat(request: Pick<Mine, "saleId">): Answer; renameSale(request: Mine & { readonly name: string }): Renamed; cancelSale(request: Mine): Answer };

const refuses = { "sale-is-unknown": 404 };
const mine = { buyerId: fromSignIn, saleId: fromPath };
const ticketsRoutes = {
  showSale: { route: "GET /sales/:saleId", takes: mine, refuses },
  showSeat: { route: "GET /sales/:saleId/seat", openTo: "everyone", takes: { saleId: fromPath }, refuses },
  renameSale: { route: "PATCH /sales/:saleId", takes: { ...mine, name: fromBody(text) }, refuses: { ...refuses, "name-is-missing": 422 } },
  cancelSale: { route: "DELETE /sales/:saleId", takes: mine, refuses },
} satisfies RoutesOf<Tickets>;

const sales = new Map<string, { buyerId: string; name: string }>();
const isHidden = ({ buyerId, saleId }: Mine, asked: string) => !sales.has(saleId) || (sales.get(saleId)?.buyerId !== buyerId && HOLE !== asked);
const tickets: Tickets = {
  showSale: async (request) => (isHidden(request, "show") ? reject("sale-is-unknown") : accept(sales.get(request.saleId))),
  showSeat: async ({ saleId }) => (sales.has(saleId) ? accept("A1") : reject("sale-is-unknown")),
  async renameSale(request) {
    if (request.name === "") return reject("name-is-missing");
    if (isHidden(request, "rename")) return reject("sale-is-unknown");
    sales.set(request.saleId, { buyerId: "ann", name: request.name });
    return accept({});
  },
  async cancelSale(request) {
    if (isHidden(request, "cancel")) return reject("sale-is-unknown", HOLE === "hint" && sales.has(request.saleId) ? { hint: "not yours" } : {});
    sales.delete(request.saleId);
    return accept({});
  },
};

Logger.overrideLogger(false);
const server = await createServer({ controllers: [endpointsOf("Tickets", tickets, ticketsRoutes)], signIn: { signedInIdOf: async ({ authorization }) => String(authorization) }, isHealthy: async () => undefined });
await server.init();

async function saleOf(buyerId: string): Promise<string> {
  sales.set("sale-1", { buyerId, name: "" });
  return "sale-1";
}

async function ask(who: string, route: string, body?: object) {
  const [method = "", url = ""] = route.split(" ");
  const answer = await server.inject({ method: method as "GET", url, payload: body && JSON.stringify(body), headers: { authorization: who } });
  return { status: answer.statusCode, body: answer.body };
}

