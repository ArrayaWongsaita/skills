import { isMissing, not } from "#shared/words";

// Why: the insurance pays for two weeks.
const LONGEST_LOAN_DAYS = 14;

const DAY = /^\d{4}-\d{2}-\d{2}$/;
const MILLISECONDS_OF_A_DAY = 86_400_000;

export function daysOf({ from, until }: { readonly from: string; readonly until: string }): number | null {
  const areDays = DAY.test(from) && DAY.test(until);
  if (not(areDays)) return null;
  const days = (Date.parse(until) - Date.parse(from)) / MILLISECONDS_OF_A_DAY + 1;
  const isAPeriod = days >= 1;
  if (isAPeriod) return days;
  return null;
}

export function isTooLong(days: number | null): boolean {
  if (isMissing(days)) return false;
  return days > LONGEST_LOAN_DAYS;
}
