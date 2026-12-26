import { tell, type ListenersOf } from "#shared/events";
import { isRejected, type Result } from "#shared/result";
import type { SaleStore } from "../../application/tickets.ports";
import { STATUSES_THAT_TAKE_A_SEAT, type PayingSale, type Sale, type SaleChange, type SaleId, type Show, type ShowId, type TicketsEvent } from "../../domain/sale.entity";

export function inMemorySales(initialShows: readonly Show[], listeners: ListenersOf<TicketsEvent>): SaleStore {
  const shows = new Map<ShowId, Show>(initialShows.map((show) => [show.id, show]));
  const sales = new Map<SaleId, Sale>();

  async function save<Decision extends Result<SaleChange, string>>(decision: Decision): Promise<Decision> {
    if (isRejected(decision)) return decision;
    const { sale, events } = decision.value;
    const before = sales.get(sale.id);
    sales.set(sale.id, sale);
    try {
      await tell(listeners, events);
    } catch (error) {
      if (before === undefined) sales.delete(sale.id);
      else sales.set(sale.id, before);
      throw error;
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
  };
}
