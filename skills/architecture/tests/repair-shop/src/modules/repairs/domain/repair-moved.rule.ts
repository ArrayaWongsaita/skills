import { accept, reject, type Result } from "#shared/result";
import { isBlank, isEmpty, isMissing, not } from "#shared/words";
import type { Part, Repair, Stage } from "./repair.entity";

const HIGHEST_PRICE_SATANG = 10_000_000;
const STEPS: readonly { readonly from: Stage; readonly to: Stage }[] = [
  { from: "waiting", to: "in-repair" },
  { from: "in-repair", to: "ready" },
  { from: "ready", to: "collected" },
];

export type MoveRejection = "stage-does-not-fit";
export type PartsRejection = "repair-is-not-open" | "parts-are-missing" | "part-is-invalid";

export function repairMoved(repair: Repair, stage: string): Result<Repair, MoveRejection> {
  const step = STEPS.find(({ from, to }) => from === repair.stage && to === stage);
  if (isMissing(step)) return reject("stage-does-not-fit");
  return accept({ ...repair, stage: step.to });
}

export function partsNoted(repair: Repair, parts: readonly Part[]): Result<Repair, PartsRejection> {
  const isInRepair = repair.stage === "in-repair";
  if (not(isInRepair)) return reject("repair-is-not-open");
  if (isEmpty(parts)) return reject("parts-are-missing");
  if (parts.some(isInvalid)) return reject("part-is-invalid", { place: parts.findIndex(isInvalid) });
  return accept({ ...repair, parts: parts.map((part) => ({ ...part, name: part.name.trim() })) });
}

function isInvalid({ name, count, priceSatang }: Part): boolean {
  const isCounted = Number.isSafeInteger(count) && count >= 1;
  const isPriced = Number.isSafeInteger(priceSatang) && priceSatang >= 0 && priceSatang <= HIGHEST_PRICE_SATANG;
  const isRight = isCounted && isPriced;
  return isBlank(name) || not(isRight);
}
