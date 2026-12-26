import { fromBody, fromPath, fromSignIn, text, type RoutesOf } from "#shared/http";
import type { LoansModule } from "../../loans.public-api";

export const loansRoutes = {
  listLoans: { route: "GET /loans", takes: { borrowerId: fromSignIn }, refuses: "nothing" },
  borrowEquipment: {
    route: "POST /loans",
    takes: { borrowerId: fromSignIn, equipmentId: fromBody(text), from: fromBody(text), until: fromBody(text), purpose: fromBody(text) },
    refuses: {
      "equipment-is-unknown": 404,
      "purpose-is-blank": 422,
      "period-is-invalid": 422,
      "period-is-in-the-past": 422,
      "period-is-too-long": 422,
      "equipment-is-taken": 409,
    },
  },
  giveBackLoan: { route: "POST /loans/:loanId/return", takes: { borrowerId: fromSignIn, loanId: fromPath }, refuses: { "loan-is-unknown": 404, "loan-is-over": 409 } },
  extendLoan: {
    route: "PUT /loans/:loanId/until",
    takes: { borrowerId: fromSignIn, loanId: fromPath, until: fromBody(text) },
    refuses: { "loan-is-unknown": 404, "loan-is-over": 409, "period-is-invalid": 422, "period-is-too-long": 422, "equipment-is-taken": 409 },
  },
} satisfies RoutesOf<LoansModule>;
