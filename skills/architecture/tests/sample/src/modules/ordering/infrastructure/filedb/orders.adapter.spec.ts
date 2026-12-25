import { DatabaseSync } from "node:sqlite";
import { describeOrders } from "../orders.contract";
import { filedbOrders } from "./orders.adapter";

describeOrders("filedb", () => filedbOrders(new DatabaseSync(":memory:")));
