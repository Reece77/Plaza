// PL-M4: Explain for the books (spec 17): any account's balance (every line posted to it), a
// front's laundering and exposure, a loan's instalment and pay owed. The API builds every line
// from displayed values; these drawers only format them.
import { Drawer, Group, Stack, Text } from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, type ReactNode } from 'react';
import { formatMoney } from '../core/lib/format';
import {
  useAccountExplain,
  useFrontExplain,
  useInventoryExplain,
  useLoanExplain,
  usePayOwedExplain,
  type AccountExplain,
  type BooksExplain,
  type FrontExplainKind,
} from '../lib/api';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';
import { DataTable } from './DataTable';

function shown(value: number, unit: string): string {
  if (unit === 'cents') return formatMoney(value);
  if (unit === 'bp') return `${(value / 100).toFixed(1)}%`;
  return String(value);
}

const TOTAL: Readonly<Record<string, string>> = {
  laundering: 'Arrived in clean cash',
  exposure: 'Exposure now',
  instalment: 'Last instalment',
  pay_owed: 'Pay owed',
  inventory: 'Product inventory',
};

export function BooksExplainBody({ data }: { data: BooksExplain }) {
  const sign = (i: number) => (i === 0 ? '' : data.how === 'subtract' ? '− ' : '+ ');
  return (
    <Stack gap={4} data-testid={`books-explain-${data.kind}`}>
      <Text size="sm" c="dimmed">
        {data.subject}
      </Text>
      {data.lines.map((line, i) => (
        <Group key={line.label} justify="space-between" wrap="nowrap">
          <Text size="sm">{line.label}</Text>
          <Text size="sm" className="tst-num" data-testid="books-explain-line">
            {sign(i)}
            {shown(line.value, line.unit)}
          </Text>
        </Group>
      ))}
      <Group justify="space-between" style={{ borderTop: '1px solid var(--tst-rule)' }} pt={4}>
        <Text size="sm" fw={600}>
          {TOTAL[data.kind]}
        </Text>
        <Text size="sm" fw={600} className="tst-num" data-testid="books-explain-total">
          {shown(data.total, data.unit)}
        </Text>
      </Group>
      {data.notes.length > 0 && (
        <Stack gap={2} mt="sm">
          {data.notes.map((n) => (
            <Group key={n.label} justify="space-between" wrap="nowrap">
              <Text size="xs" c="dimmed">
                {n.label}
              </Text>
              <Text size="xs" c="dimmed" className="tst-num">
                {shown(n.value, n.unit)}
              </Text>
            </Group>
          ))}
        </Stack>
      )}
    </Stack>
  );
}

type Line = AccountExplain['lines'][number];
const helper = createColumnHelper<GameTableFeatures, Line>();

function AccountLines({ lines }: { lines: Line[] }) {
  const columns = useMemo(
    () =>
      helper.columns([
        helper.accessor('date_label', { header: 'Month' }),
        helper.accessor('memo', { header: 'Entry' }),
        helper.accessor('amount_cents', {
          header: 'Amount',
          cell: ({ getValue }) => <span className="tst-num">{formatMoney(getValue())}</span>,
        }),
      ]),
    [],
  );
  const table = useTable({ features: gameTableFeatures, columns, data: lines });
  return (
    <DataTable
      table={table}
      label="Lines posted"
      rowTestId="account-line"
      empty="Nothing has been posted to this account yet."
    />
  );
}

function Shell({
  title,
  onClose,
  pending,
  error,
  children,
}: {
  title: string;
  onClose: () => void;
  pending: boolean;
  error: Error | null;
  children: ReactNode;
}) {
  return (
    <Drawer opened onClose={onClose} position="right" size="lg" title={title}>
      {pending && <Text size="sm">Loading…</Text>}
      {error && <Text c="red">{error.message}</Text>}
      {children}
    </Drawer>
  );
}

export function AccountExplainDrawer({
  slug,
  code,
  name,
  onClose,
}: {
  slug: string;
  code: string;
  name: string;
  onClose: () => void;
}) {
  const explain = useAccountExplain(slug, code, true);
  const e = explain.data;
  return (
    <Shell
      title={`Explain: ${name}`}
      onClose={onClose}
      pending={explain.isPending}
      error={explain.error}
    >
      {e && (
        <Stack gap="md" data-testid="account-explain">
          <Text className="tst-num" fw={600} size="xl" data-testid="account-explain-total">
            {formatMoney(e.total_cents)}
          </Text>
          <AccountLines lines={e.lines} />
        </Stack>
      )}
    </Shell>
  );
}

export function FrontExplainDrawer({
  slug,
  frontId,
  what,
  onClose,
}: {
  slug: string;
  frontId: number;
  what: FrontExplainKind;
  onClose: () => void;
}) {
  const explain = useFrontExplain(slug, frontId, what, true);
  return (
    <Shell
      title={`Front ${frontId}: ${what}`}
      onClose={onClose}
      pending={explain.isPending}
      error={explain.error}
    >
      {explain.data && <BooksExplainBody data={explain.data} />}
    </Shell>
  );
}

export function LoanExplainDrawer({
  slug,
  loanId,
  onClose,
}: {
  slug: string;
  loanId: number;
  onClose: () => void;
}) {
  const explain = useLoanExplain(slug, loanId, true);
  return (
    <Shell
      title={`Loan ${loanId}`}
      onClose={onClose}
      pending={explain.isPending}
      error={explain.error}
    >
      {explain.data && <BooksExplainBody data={explain.data} />}
    </Shell>
  );
}

export function PayOwedExplainDrawer({ slug, onClose }: { slug: string; onClose: () => void }) {
  const explain = usePayOwedExplain(slug, true);
  return (
    <Shell title="Pay owed" onClose={onClose} pending={explain.isPending} error={explain.error}>
      {explain.data && <BooksExplainBody data={explain.data} />}
    </Shell>
  );
}

// PL-M10c: the lots owned at each product's mean cost, summing to the inventory balance
export function InventoryExplainDrawer({ slug, onClose }: { slug: string; onClose: () => void }) {
  const explain = useInventoryExplain(slug, true);
  return (
    <Shell
      title="Product inventory"
      onClose={onClose}
      pending={explain.isPending}
      error={explain.error}
    >
      {explain.data && <BooksExplainBody data={explain.data} />}
    </Shell>
  );
}
