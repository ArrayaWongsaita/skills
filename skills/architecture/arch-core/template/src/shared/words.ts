export function isMissing<Value>(value: Value | null | undefined): value is null | undefined {
  return value === null || value === undefined;
}

export function isPresent<Value>(value: Value | null | undefined): value is Value {
  return value !== null && value !== undefined;
}

export function isBlank(text: string): boolean {
  return text.trim().length === 0;
}

export function isEmpty(list: readonly unknown[]): boolean {
  return list.length === 0;
}

export function not(condition: boolean): boolean {
  return !condition;
}

type Span = { readonly hours?: number; readonly minutes?: number; readonly seconds?: number; readonly milliseconds?: number };

/** `timeAfter(paidAt, { hours: 2 })`. There are no days: how long one is depends on the place, so it belongs to a calendar day. */
export function timeAfter(moment: Date, { hours = 0, minutes = 0, seconds = 0, milliseconds = 0 }: Span): Date {
  return new Date(moment.getTime() + ((hours * 60 + minutes) * 60 + seconds) * 1000 + milliseconds);
}

export function timeBefore(moment: Date, { hours = 0, minutes = 0, seconds = 0, milliseconds = 0 }: Span): Date {
  return timeAfter(moment, { hours: -hours, minutes: -minutes, seconds: -seconds, milliseconds: -milliseconds });
}
