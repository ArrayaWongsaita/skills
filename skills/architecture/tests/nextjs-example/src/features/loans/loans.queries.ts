import "server-only";
import { loansModule, signedInPersonId } from "#hosts/nextjs-lending.host";
import { isMissing } from "#shared/words";

/** The loans of who is signed in, the newest first, or null when nobody is. */
export async function findMyLoans() {
  const borrowerId = await signedInPersonId();
  if (isMissing(borrowerId)) return null;
  return loansModule().listLoans({ borrowerId });
}
