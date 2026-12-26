import "server-only";
import { cookies } from "next/headers";
import { actionFor } from "#shared/form/action";
import { createLendingModules, openLendingStores } from "./lending.modules";

export type { EquipmentModule, EquipmentView } from "#modules/equipment/equipment.public-api";
export type { LoansModule, LoanView } from "#modules/loans/loans.public-api";

// Why: Next.js loads this file more than once, and again after every edit. Only the stores are kept, so that a rule that was edited counts at once.
const keptByTheProcess = globalThis as { lendingStores?: ReturnType<typeof openLendingStores> };

const lending = () => createLendingModules((keptByTheProcess.lendingStores ??= openLendingStores()));

export const equipmentModule = () => lending().equipment;
export const loansModule = () => lending().loans;

/** Who is signed in, or null. */
export async function signedInPersonId(): Promise<string | null> {
  const token = (await cookies()).get("session")?.value ?? "";
  // Pretended: this believes whoever writes the cookie. A real app asks its sessions here, whose token it is.
  return token.startsWith("token-of-") ? token.slice("token-of-".length) : null;
}

export const signedInAction = actionFor(signedInPersonId);
