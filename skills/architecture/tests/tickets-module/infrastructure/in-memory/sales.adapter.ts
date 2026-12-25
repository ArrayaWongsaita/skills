import { accept, reject } from "#shared/result";
import type { Sales } from "../../application/tickets.ports";
import { isPaid, isPaying, type PaidSale, type PayingSale, type Sale, type SaleChange, type SaleId, type SeatSold, type Show, type ShowId } from "../../domain/sale.entity";

export function inMemorySales(initialShows: readonly Show[] = []): Sales {
  const shows = new Map<ShowId, Show>(initialShows.map((show) => [show.id, show]));
  const sales = new Map<SaleId, Sale>();
  const unpublished = new Set<SeatSold>();

  function isStale({ sale, shows: changedShows }: SaleChange<Sale>): boolean {
    const storedVersion = sales.get(sale.id)?.version ?? 0;
    return storedVersion !== sale.version || changedShows.some((show) => shows.get(show.id)?.version !== show.version);
  }

  return {
    showOf: async (showId) => shows.get(showId) ?? null,
    async showOfSale(sale) {
      const show = shows.get(sale.showId);
      if (show === undefined) throw new Error(`The show of sale ${sale.id} is gone`);
      return show;
    },
    saleOf: async (saleId) => sales.get(saleId) ?? null,
    saleOfBuyer: async (showId, buyerId) => [...sales.values()].filter(isOpen).find((sale) => sale.showId === showId && sale.buyerId === buyerId) ?? null,
    async save(change) {
      if (isStale(change)) return reject("changed-meanwhile");
      const sale = { ...change.sale, version: change.sale.version + 1 };
      sales.set(sale.id, sale);
      for (const show of change.shows) shows.set(show.id, { ...show, version: show.version + 1 });
      for (const event of change.events) unpublished.add(event);
      return accept(sale);
    },
    unfinishedSales: async () => [...sales.values()].filter(isPaying),
    unpublishedEvents: async () => [...unpublished],
    async markPublished(event) {
      unpublished.delete(event);
    },
  };
}

function isOpen(sale: Sale): sale is PayingSale | PaidSale {
  return isPaying(sale) || isPaid(sale);
}
