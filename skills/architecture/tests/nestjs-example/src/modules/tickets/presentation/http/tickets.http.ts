import { fromBody, fromSignIn, text, type RoutesOf } from "#shared/http";
import type { Tickets } from "../../tickets.public-api";

export const ticketsRoutes = {
  buySeat: {
    route: "POST /sales",
    takes: { buyerId: fromSignIn, showId: fromBody(text) },
    refuses: { "show-is-unknown": 404, "show-is-sold-out": 409, "no-answer": 409, "payment-declined": 402 },
  },
} satisfies RoutesOf<Tickets>;
