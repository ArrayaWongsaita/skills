import Link from "next/link";
import { ConfirmDialog } from "#shared/blocks/confirm-dialog";
import { Day } from "#shared/blocks/day";
import { EmptyState } from "#shared/blocks/empty-state";
import { FormDialog } from "#shared/blocks/form-dialog";
import { Notice } from "#shared/blocks/notice";
import { Button } from "#shared/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "#shared/ui/table";
import { isEmpty, isMissing } from "#shared/words";
import { ExtendLoanForm } from "./extend-loan-form";
import { LoanStatus } from "./loan-status";
import { giveBackLoan } from "./loans.actions";
import { findMyLoans } from "./loans.queries";

export async function MyLoans() {
  const loans = await findMyLoans();
  if (isMissing(loans)) return <Notice title="Sign in to see your loans" />;
  if (isEmpty(loans)) {
    return (
      <EmptyState title="You have borrowed nothing yet">
        <Link href="/equipment">See the equipment</Link>
      </EmptyState>
    );
  }
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Equipment</TableHead>
          <TableHead>Days</TableHead>
          <TableHead>Purpose</TableHead>
          <TableHead>Status</TableHead>
          <TableHead />
        </TableRow>
      </TableHeader>
      <TableBody>
        {loans.map(({ loanId, equipmentId, equipmentName, from, until, purpose, status }) => (
          <TableRow key={loanId}>
            <TableCell>
              <Link className="underline underline-offset-4" href={`/equipment/${equipmentId}`}>
                {equipmentName}
              </Link>
            </TableCell>
            <TableCell>
              <Day value={from} /> to <Day value={until} />
            </TableCell>
            <TableCell>{purpose}</TableCell>
            <TableCell>
              <LoanStatus status={status} />
            </TableCell>
            <TableCell className="flex justify-end gap-2">
              {status === "open" && (
                <>
                  <FormDialog trigger={<Button variant="outline">Extend</Button>} title="Keep it longer">
                    <ExtendLoanForm loanId={loanId} until={until} />
                  </FormDialog>
                  <ConfirmDialog trigger={<Button variant="outline">Give back</Button>} title={`Give back ${equipmentName}?`} confirmLabel="Give back" confirmAction={giveBackLoan.bind(null, { loanId })}>
                    Somebody else can borrow it then.
                  </ConfirmDialog>
                </>
              )}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
