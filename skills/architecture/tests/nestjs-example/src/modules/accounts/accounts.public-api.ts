export type AccountsNeeds = { readonly sessions: { personOf(token: string): Promise<string | null>; end(token: string): Promise<void> } };

export type Accounts = ReturnType<typeof createAccounts>;

export function createAccounts({ sessions }: AccountsNeeds) {
  return { personOf: (token: string) => sessions.personOf(token), end: (token: string) => sessions.end(token) };
}
