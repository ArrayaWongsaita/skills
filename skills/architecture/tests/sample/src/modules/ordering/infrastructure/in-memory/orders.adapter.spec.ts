import { describeOrders } from "../orders.contract";
import { inMemoryOrders } from "./orders.adapter";

describeOrders("in-memory", inMemoryOrders);
