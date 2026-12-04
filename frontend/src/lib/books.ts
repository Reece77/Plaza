// PL-M4: the Books screen's grouping of a book's accounts under the API's type totals. It
// groups and labels only: every amount, totals included, comes from the API.
import type { BookData } from './api';

export type Account = BookData['accounts'][number];

export const TYPE_LABEL: Readonly<Record<string, string>> = {
  asset: 'Assets',
  liability: 'Liabilities',
  equity: 'Equity',
  income: 'Income',
  cost: 'Costs',
};

export interface AccountGroup {
  type: string;
  label: string;
  totalCents: number;
  accounts: Account[];
}

/** One group per type the API totals, in its order, each with its accounts in theirs. */
export function groupAccounts(book: BookData): AccountGroup[] {
  return book.type_totals.map((t) => ({
    type: t.type,
    label: TYPE_LABEL[t.type] ?? t.type,
    totalCents: t.total_cents,
    accounts: book.accounts.filter((a) => a.type === t.type),
  }));
}
