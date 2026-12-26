import { LOCALE } from "#shared/form/language";

const written = new Intl.DateTimeFormat(LOCALE, { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

/** A calendar day, which is stored as "2026-03-10". */
export function Day({ value }: { value: string }) {
  return <time dateTime={value}>{written.format(new Date(value))}</time>;
}
