import { createLendingModules, openLendingStores } from "./lending.modules";
import { runLendingDesk } from "./nestjs-lending.host";
import { stopOnSignal } from "./nestjs-server.host";

const running = await runLendingDesk(createLendingModules(openLendingStores()), Number(process.env.PORT ?? 4000));
stopOnSignal(running.close);
