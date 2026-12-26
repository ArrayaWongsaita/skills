import { z } from "zod";

const day = z.string().min(1, "Choose a day");

export const borrowSchema = z.object({ equipmentId: z.string(), from: day, until: day, purpose: z.string().trim().min(1, "Say what you need it for") });
export const extendSchema = z.object({ loanId: z.string(), until: day });
export const giveBackSchema = z.object({ loanId: z.string() });

export type BorrowFields = z.input<typeof borrowSchema>;
export type ExtendFields = z.input<typeof extendSchema>;
