import { LOCALE } from "#shared/form/language";

const written = new Intl.NumberFormat(LOCALE, { style: "currency", currency: "THB", currencyDisplay: "narrowSymbol" });

/** An amount in baht, which is stored in satang. */
export function Money({ satang }: { satang: number }) {
  return <span className="tabular-nums">{written.format(satang / 100)}</span>;
}
