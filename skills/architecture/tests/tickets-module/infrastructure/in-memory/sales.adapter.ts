import type { StoredEvent } from "#shared/events";
import { isAccepted } from "#shared/result";
import type { Sales } from "../../application/tickets.ports";
import type { PayingSale, Sale, SaleId, Show, ShowId, TicketsEvent } from "../../domain/sale.entity";

export function inMemorySales(initialShows: readonly Show[] = []): Sales {
  const shows = new Map<ShowId, Show>(initialShows.map((show) => [show.id, show]));
  const sales = new Map<SaleId, Sale>();
  const unpublished = new Set<StoredEvent<TicketsEvent>>();
  let position = 0;

  return {
    async change({ showId, buyerId }, decide) {
      const salesOfShow = [...sales.values()].filter((sale) => sale.showId === showId);
      const decision = decide({
        show: shows.get(showId) ?? null,
        seatsTaken: salesOfShow.filter(({ status }) => status !== "declined").length,
        salesOfBuyer: salesOfShow.filter((sale) => sale.buyerId === buyerId),
      });
      if (isAccepted(decision)) {
        sales.set(decision.value.sale.id, decision.value.sale);
        for (const event of decision.value.events) unpublished.add({ position: (position += 1), event });
      }
      return decision;
    },
    saleOf: async (saleId) => sales.get(saleId) ?? null,
    unfinishedSales: async () => [...sales.values()].filter((sale): sale is PayingSale => sale.status === "paying"),
    unpublishedEvents: async () => [...unpublished],
    async markPublished(stored) {
      unpublished.delete(stored);
    },
  };
}
