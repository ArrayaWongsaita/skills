import { isLessThan, moneyFromSatang, type Money } from "#shared/money.value";

// Why: below this amount the delivery costs more than the order earns.
const MINIMUM_ORDER = moneyFromSatang(1000);

export function isBelowMinimumOrder(total: Money): boolean {
  return isLessThan(total, MINIMUM_ORDER);
}
