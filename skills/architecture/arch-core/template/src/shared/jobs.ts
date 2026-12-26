/** The work of a job that has a list. One item that fails does not hold up the others, and is told at the end. */
export async function forEachInTurn<Item>(items: readonly Item[], work: (item: Item) => Promise<unknown>): Promise<void> {
  const failures: unknown[] = [];
  for (const item of items) {
    try {
      await work(item);
    } catch (error) {
      failures.push(error);
    }
  }
  if (failures.length > 0) throw new Error(`${failures.length} of ${items.length} failed, the first with: ${String(failures[0])}`, { cause: failures[0] });
}
