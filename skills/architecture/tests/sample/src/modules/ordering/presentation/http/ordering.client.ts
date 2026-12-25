import { askApi } from "#shared/http";
import type { Ordering } from "../../ordering.public-api";

export function orderingOverHttp(api: string): Ordering {
  return { buyProduct: (request) => askApi("POST", `${api}/orders`, request) };
}
