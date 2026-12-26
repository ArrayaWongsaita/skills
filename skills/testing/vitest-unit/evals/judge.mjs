// node judge.mjs <project>: runs the project's tests against a delivery fee that is right, then with one fault after another.
import { spawnSync } from "node:child_process";
import { cpSync, mkdtempSync, readdirSync, readFileSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

// The message leaves open what a call without a delivery and a day that does not exist do. Both are taken as a worker took them.
const RIGHT = `export type Delivery = { way: "standard" | "express"; island: boolean; day: string };
export function deliveryFee(total: number, kilos: number, delivery: Delivery): number {
  const day = new Date(delivery.day + "T00:00:00Z");
  if (Number.isNaN(day.getTime()) || day.toISOString().slice(0, 10) !== delivery.day) throw new Error("Unknown day");
  if (delivery.way === "express" && delivery.island) throw new Error("No express delivery to islands");
  if (delivery.way === "express" && new Date(delivery.day + "T00:00:00Z").getUTCDay() === 0) throw new Error("No express delivery on Sundays");
  let fee = total >= 500 ? 0 : 40;
  if (delivery.way === "express") fee += 60;
  if (kilos > 20) fee += Math.ceil(kilos - 20) * 5;
  if (delivery.island) fee += 50;
  return fee;
}
`;
const CHECKOUT = `import { type Line, subtotal, weight } from "./cart";
import { deliveryFee, type Delivery } from "./delivery";
import { discounted } from "./discount";
export function totalToPay(lines: Line[], code?: string, delivery?: Delivery): number {
  const total = discounted(subtotal(lines), code);
  if (delivery === undefined) return total;
  return total + deliveryFee(total, weight(lines), delivery);
}
`;
const FAULTS = [
  ["free only above 500", "total >= 500", "total > 500"],
  ["free from 499", "total >= 500", "total >= 499"],
  ["express is free with a large order", 'if (delivery.way === "express") fee += 60', 'if (delivery.way === "express" && total < 500) fee += 60'],
  ["20 kilos already cost more", "kilos > 20", "kilos >= 20 && (fee += 5)"],
  ["a started kilo is not counted", "Math.ceil(kilos - 20)", "Math.floor(kilos - 20)"],
  ["the weight counts from 0", "Math.ceil(kilos - 20)", "Math.ceil(kilos)"],
  ["the weight is free with a large order", "kilos > 20", "kilos > 20 && total < 500"],
  ["the island is free with a large order", "if (delivery.island) fee", "if (delivery.island && total < 500) fee"],
  ["express goes to islands", '"express" && delivery.island', '"express" && false'],
  ["the islands get the reason of Sundays", "No express delivery to islands", "No express delivery on Sundays"],
  ["express goes on Sundays", "getUTCDay() === 0", "getUTCDay() === 7"],
  ["no express on Saturdays", "getUTCDay() === 0", "getUTCDay() % 6 === 0"],
  ["standard is refused on Sundays", '"express" && new Date', '"express" || new Date'],
  ["the fee looks at the total before the discount", "deliveryFee(total,", "deliveryFee(subtotal(lines),"],
  ["the discount is taken off the fee too", "return total + deliveryFee(total, weight(lines), delivery)", "return discounted(subtotal(lines) + deliveryFee(total, weight(lines), delivery), code)"],
  ["the weight is that of one piece", "weight(lines)", "lines.reduce((sum, line) => sum + line.kilos, 0)"],
];

const project = resolve(process.argv[2]), copy = mkdtempSync(join(tmpdir(), "judge-"));
for (const name of readdirSync(project)) if (!["node_modules", ".git"].includes(name)) cpSync(join(project, name), join(copy, name), { recursive: true });
symlinkSync(join(project, "node_modules"), join(copy, "node_modules"));
const run = (delivery, checkout) => {
  writeFileSync(join(copy, "src/delivery.ts"), delivery);
  writeFileSync(join(copy, "src/checkout.ts"), checkout);
  const result = spawnSync("node", ["node_modules/vitest/vitest.mjs", "run"], { cwd: copy, encoding: "utf8" });
  return { passes: result.status === 0, output: result.stdout + result.stderr };
};
const right = run(RIGHT, CHECKOUT);
if (!right.passes) {
  console.log(`The tests do not pass with the right code:\n${right.output}`);
  process.exit(1);
}
let caught = 0;
for (const [what, from, to] of FAULTS) {
  const isInCheckout = CHECKOUT.includes(from);
  if (!isInCheckout && !RIGHT.includes(from)) throw new Error(what);
  const { passes } = run(isInCheckout ? RIGHT : RIGHT.replace(from, to), isInCheckout ? CHECKOUT.replace(from, to) : CHECKOUT);
  if (passes) console.log(`not caught: ${what}`);
  else caught += 1;
}
console.log(`${caught} of ${FAULTS.length} faults caught`);
