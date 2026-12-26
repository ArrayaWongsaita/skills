import { equipmentRoutes } from "#modules/equipment/presentation/http/equipment.http";
import { loansRoutes } from "#modules/loans/presentation/http/loans.http";
import { byCookie, endpointsOf } from "#shared/nestjs-responses";
import type { LendingModules } from "./lending.modules";
import { createServer, runServer, type Running } from "./nestjs-server.host";

const TOKEN = "token-of-";

export async function runLendingDesk({ equipment, loans }: LendingModules, port?: number): Promise<Running> {
  const server = await createServer({
    controllers: [endpointsOf("Equipment", equipment, equipmentRoutes), endpointsOf("Loans", loans, loansRoutes)],
    signIn: byCookie("session", (token) => Promise.resolve(token.startsWith(TOKEN) ? token.slice(TOKEN.length) : null)),
    isHealthy: () => Promise.resolve(),
  });
  return runServer(server, { port, host: "127.0.0.1" });
}
