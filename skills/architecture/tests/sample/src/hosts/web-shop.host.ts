import type { Program } from "typescript";
import { orderingRoutes } from "#modules/ordering/presentation/web/ordering.routes";
import { createShopModules } from "./shop.modules";

export type PretendWebFramework = Program;

export function createShopSite() {
  return orderingRoutes(createShopModules().ordering);
}
