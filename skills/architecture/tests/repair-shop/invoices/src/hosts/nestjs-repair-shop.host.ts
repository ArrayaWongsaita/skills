import { customersRoutes } from "#modules/customers/presentation/http/customers.http";
import { invoicesRoutes } from "#modules/invoices/presentation/http/invoices.http";
import { repairsRoutes } from "#modules/repairs/presentation/http/repairs.http";
import { byCookie, endpointsOf } from "#shared/nestjs-responses";
import { createServer, runServer, type Running } from "./nestjs-server.host";
import { createShopModules, openShopStores } from "./repair-shop.modules";

const TOKEN = "token-of-";

export async function runRepairShop(port: number): Promise<Running> {
  const { customers, repairs, invoices } = createShopModules(openShopStores());
  const server = await createServer({
    controllers: [endpointsOf("Customers", customers, customersRoutes), endpointsOf("Repairs", repairs, repairsRoutes), endpointsOf("Invoices", invoices, invoicesRoutes)],
    signIn: byCookie("session", (token) => Promise.resolve(token.startsWith(TOKEN) ? token.slice(TOKEN.length) : null)),
    isHealthy: () => Promise.resolve(),
  });
  return runServer(server, { port, host: "127.0.0.1" });
}
