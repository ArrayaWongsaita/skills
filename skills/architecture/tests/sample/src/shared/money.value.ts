export type Money = { readonly satang: number };

export function moneyFromSatang(satang: number): Money {
  return { satang };
}

export function isLessThan(money: Money, other: Money): boolean {
  return money.satang < other.satang;
}
