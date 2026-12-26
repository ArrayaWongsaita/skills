import type { StoredEvent } from "#shared/events";
import { isAccepted, type Result } from "#shared/result";
import type { SaleStore } from "../../application/tickets.ports";
import { STATUSES_THAT_TAKE_A_SEAT, type PayingSale, type Sale, type SaleChange, type SaleId, type Show, type ShowId, type TicketsEvent } from "../../domain/sale.entity";

export function inMemorySales(initialShows: readonly Show[] = []): SaleStore {
  const shows = new Map<ShowId, Show>(initialShows.map((show) => [show.id, show]));
  const sales = new Map<SaleId, Sale>();
  const unpublished = new Set<StoredEvent<TicketsEvent>>();
  let position = 0;

  function save<Decision extends Result<SaleChange, string>>(decision: Decision): Decision {
    if (isAccepted(decision)) {
      sales.set(decision.value.sale.id, decision.value.sale);
      for (const event of decision.value.events) unpublished.add({ position: (position += 1), event });
    }
    return decision;
  }

  return {
    async change({ showId, buyerId }, decide) {
      const salesOfShow = [...sales.values()].filter((sale) => sale.showId === showId);
      const seatsTaken = salesOfShow.filter(({ status }) => STATUSES_THAT_TAKE_A_SEAT.includes(status)).length;
      return save(decide({ show: shows.get(showId) ?? null, seatsTaken, salesOfBuyer: salesOfShow.filter((sale) => sale.buyerId === buyerId) }));
    },
    async changeSale({ id }, decide) {
      const found = sales.get(id);
      if (!found) throw new Error(`The sale ${id} is gone`);
      return save(decide(found));
    },
    unfinishedSales: async () => [...sales.values()].filter((sale): sale is PayingSale => sale.status === "paying"),
    unpublishedEvents: async () => [...unpublished],
    async markPublished(stored) {
      unpublished.delete(stored);
    },
  };
}
