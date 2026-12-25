import type { Program } from "typescript";
import { orderingSite } from "#modules/ordering/presentation/web/ordering.routes";
import { createShopModules } from "./shop.modules";

export type PretendWebFramework = Program;

export function createShopSite() {
  return orderingSite(createShopModules().ordering);
}
