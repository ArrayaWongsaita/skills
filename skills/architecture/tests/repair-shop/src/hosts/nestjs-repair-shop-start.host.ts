import { runRepairShop } from "./nestjs-repair-shop.host";
import { stopOnSignal } from "./nestjs-server.host";

const running = await runRepairShop(Number(process.env.PORT ?? 4000));
stopOnSignal(running.close);
