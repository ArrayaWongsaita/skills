const baht = new Intl.NumberFormat("en-US", { style: "currency", currency: "THB", currencyDisplay: "narrowSymbol" });

/** An amount in baht. */
export function Money({ satang }: { satang: number }) {
  return <span className="tabular-nums">{baht.format(satang / 100)}</span>;
}
