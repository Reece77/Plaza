// PL-M7a: organisations' December rows (History screen and a rival's page), a TanStack table.
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { DataTable } from './DataTable';
import type { HistoryItem } from '../lib/api';
import { sizeRank } from '../lib/rivals';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';

const helper = createColumnHelper<GameTableFeatures, HistoryItem>();

const COLUMNS = helper.columns([
  helper.accessor('year', {
    header: 'Year',
    sortFn: 'basic',
    cell: (c) => <span className="tst-num">{c.getValue()}</span>,
  }),
  helper.accessor('name', { header: 'Organisation', sortFn: 'alphanumeric' }),
  helper.accessor('plazas', {
    header: 'Plazas',
    sortFn: 'basic',
    cell: (c) => <span className="tst-num">{c.getValue()}</span>,
  }),
  helper.accessor((h) => sizeRank(h.members_band), {
    id: 'size',
    header: 'Size',
    cell: (c) => c.row.original.members_band,
  }),
  helper.accessor((h) => h.products.join(', '), { id: 'products', header: 'Products' }),
]);

export function HistoryTable({ rows, label }: { rows: HistoryItem[]; label: string }) {
  const table = useTable({
    features: gameTableFeatures,
    columns: COLUMNS,
    data: rows,
    getRowId: (h) => `${h.year}-${h.org_id}`,
    initialState: { sorting: [{ id: 'year', desc: true }] },
  });
  return <DataTable table={table} label={label} rowTestId="history-row" empty="No December yet." />;
}
