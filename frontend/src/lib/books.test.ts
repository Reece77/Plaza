import { describe, expect, it } from 'vitest';
import type { BookData } from './api';
import { groupAccounts } from './books';

const book: BookData = {
  book: 'clean',
  cash_cents: 500,
  accounts: [
    { code: 'C1000_cash', name: 'Clean cash', type: 'asset', balance_cents: 500 },
    { code: 'C1300_leader_account', name: "Leader's account", type: 'asset', balance_cents: 0 },
    { code: 'C4000_front_revenue', name: 'Front revenue', type: 'income', balance_cents: -900 },
    { code: 'C5000_front_costs', name: 'Front costs', type: 'cost', balance_cents: 400 },
  ],
  type_totals: [
    { type: 'asset', total_cents: 500 },
    { type: 'income', total_cents: -900 },
    { type: 'cost', total_cents: 400 },
  ],
};

describe('groupAccounts', () => {
  it('groups accounts under the API totals, in order, without computing any amount', () => {
    const groups = groupAccounts(book);
    expect(groups.map((g) => g.label)).toEqual(['Assets', 'Income', 'Costs']);
    expect(groups.map((g) => g.totalCents)).toEqual([500, -900, 400]);
    expect(groups[0].accounts.map((a) => a.code)).toEqual(['C1000_cash', 'C1300_leader_account']);
  });

  it('shows a type with no accounts in the chart as an empty group', () => {
    const groups = groupAccounts({ ...book, type_totals: [{ type: 'equity', total_cents: 0 }] });
    expect(groups).toEqual([{ type: 'equity', label: 'Equity', totalCents: 0, accounts: [] }]);
  });
});
