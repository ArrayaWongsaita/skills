const words = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

/** A calendar day that is stored as "2026-03-10". */
export function Day({ value }: { value: string }) {
  return <time dateTime={value}>{words.format(new Date(value))}</time>;
}
