// Books (spec 10, 17; PL-M4): the dirty and clean books side by side, each account with its
// balance and Explain; the fronts with last month's laundering, capacity used and exposure,
// and a panel to buy, sell and set the monthly amount; financiers and loans with borrow and
// repay; pay owed; the leader's account with pay and pay back. Every number comes from the
// API; refusals come back as the API's messages.
import {
  Alert,
  Badge,
  Button,
  Card,
  Group,
  NumberInput,
  Select,
  SimpleGrid,
  Stack,
  Text,
  Title,
} from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState } from 'react';
import { useParams } from 'react-router';
import {
  AccountExplainDrawer,
  FrontExplainDrawer,
  InventoryExplainDrawer,
  LoanExplainDrawer,
  PayOwedExplainDrawer,
} from '../components/BooksExplain';
import { DataTable } from '../components/DataTable';
import { ExplainButton } from '../components/SupplyExplain';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoney } from '../core/lib/format';
import {
  useBooks,
  useBooksAction,
  useMap,
  type BookData,
  type BooksActionBody,
  type BooksData,
  type Financier,
  type Front,
  type FrontExplainKind,
  type Loan,
} from '../lib/api';
import { groupAccounts, type Account } from '../lib/books';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';
import { AreaOwner } from '../components/AreaOwner';

const pct = (bp: number) => `${(bp / 100).toFixed(1)}%`;
const dollars = (cents: number) => Math.round(cents / 100);
const cents = (amount: number) => Math.round(amount * 100);

type Act = (body: BooksActionBody) => void;
// PL-M10c: the product inventory line explains by product, not by ledger line
const INVENTORY_ACCOUNT = 'D1100_product_inventory';
type ExplainTarget =
  | { kind: 'account'; code: string; name: string }
  | { kind: 'front'; id: number; what: FrontExplainKind }
  | { kind: 'loan'; id: number }
  | { kind: 'owed' }
  | { kind: 'inventory' };

function Money({
  label,
  value,
  onExplain,
  testId,
}: {
  label: string;
  value: number;
  onExplain?: () => void;
  testId: string;
}) {
  return (
    <Group justify="space-between" wrap="nowrap">
      <Text size="sm" c="dimmed">
        {label}{' '}
        {onExplain && (
          <ExplainButton label={label} onClick={onExplain} testId={`explain-${testId}`} />
        )}
      </Text>
      <Text size="sm" className="tst-num" data-testid={testId}>
        {formatMoney(value)}
      </Text>
    </Group>
  );
}

function BookCard({ book, explain }: { book: BookData; explain: (a: Account) => void }) {
  return (
    <Card withBorder data-testid={`book-${book.book}`}>
      <Title order={4} mb="xs">
        {book.book === 'dirty' ? 'Dirty book' : 'Clean book'}
      </Title>
      <Stack gap={8}>
        {groupAccounts(book).map((group) => (
          <Stack gap={2} key={group.type}>
            <Group justify="space-between">
              <Text size="xs" fw={600} tt="uppercase" c="dimmed">
                {group.label}
              </Text>
              <Text size="xs" fw={600} className="tst-num" c="dimmed">
                {formatMoney(group.totalCents)}
              </Text>
            </Group>
            {group.accounts.map((a) => (
              <Money
                key={a.code}
                label={a.name}
                value={a.balance_cents}
                onExplain={() => explain(a)}
                testId={`account-${a.code}`}
              />
            ))}
          </Stack>
        ))}
      </Stack>
    </Card>
  );
}

const frontHelper = createColumnHelper<GameTableFeatures, Front>();

function FrontPanel({
  front,
  act,
  busy,
  explain,
}: {
  front: Front;
  act: Act;
  busy: boolean;
  explain: (what: FrontExplainKind) => void;
}) {
  const [amount, setAmount] = useState<number>(dollars(front.planned_cents));
  return (
    <Stack gap={6} data-testid="front-panel">
      <Text fw={600} size="lg">
        Front {front.id}: {front.type_name}
      </Text>
      <Group gap={6}>
        <Badge variant="light" color="gray">
          {front.plaza_name}
        </Badge>
        <Badge variant="light" color={front.exposure_band === 'low' ? 'gray' : 'orange'}>
          Exposure {front.exposure_band}
        </Badge>
        {front.frozen && (
          <Badge variant="light" color="red" data-testid="front-frozen">
            Frozen until {front.frozen_until_label}
          </Badge>
        )}
      </Group>
      <Money label="Book value" value={front.book_value_cents} testId="front-book-value" />
      <Text size="sm" fw={600} mt="xs">
        Last month
      </Text>
      {front.worked ? (
        <>
          <Money label="Lawful revenue" value={front.revenue_cents} testId="front-revenue" />
          <Money label="Costs" value={front.costs_cents} testId="front-costs" />
          <Money label="Plausible amount" value={front.plausible_cents} testId="front-plausible" />
          <Money label="Ceiling" value={front.ceiling_cents} testId="front-ceiling" />
          <Money
            label="Arrived in clean cash"
            value={front.arrived_cents}
            onExplain={() => explain('laundering')}
            testId="front-arrived"
          />
          <Group justify="space-between" wrap="nowrap">
            <Text size="sm" c="dimmed">
              Exposure{' '}
              <ExplainButton
                label="exposure"
                onClick={() => explain('exposure')}
                testId="explain-front-exposure"
              />
            </Text>
            <Text size="sm" className="tst-num" data-testid="front-exposure">
              {pct(front.exposure_bp)} ({front.exposure_band})
            </Text>
          </Group>
          <Group justify="space-between" wrap="nowrap">
            <Text size="sm" c="dimmed">
              Capacity used
            </Text>
            <Text size="sm" className="tst-num" data-testid="front-capacity-used">
              {pct(front.capacity_used_bp)}
            </Text>
          </Group>
          {front.audited && (
            <Text size="sm" c="red" data-testid="front-audited">
              Audited: penalty {formatMoney(front.penalty_cents)}
            </Text>
          )}
        </>
      ) : (
        <Text size="xs" c="dimmed" data-testid="front-not-worked">
          Not run yet: its first month comes at the next Continue.
        </Text>
      )}
      <Text size="sm" fw={600} mt="xs">
        Laundering
      </Text>
      <Text size="xs" c="dimmed">
        Fee {pct(front.fee_bp)}, leakage {pct(front.leakage_bp)}; up to{' '}
        {formatMoney(front.max_planned_cents)} a month.
      </Text>
      <Group align="flex-end" wrap="nowrap">
        <NumberInput
          label="Dirty cash a month ($)"
          min={0}
          max={dollars(front.max_planned_cents)}
          value={amount}
          onChange={(v) => setAmount(typeof v === 'number' ? v : 0)}
          data-testid="front-amount"
        />
        <Button
          size="xs"
          disabled={busy}
          onClick={() =>
            act({ kind: 'set_laundering', front_id: front.id, amount_cents: cents(amount) })
          }
          data-testid="front-amount-save"
        >
          Set
        </Button>
      </Group>
      <Group mt="xs">
        <Button
          size="xs"
          variant="light"
          color="red"
          disabled={busy}
          onClick={() => act({ kind: 'sell_front', front_id: front.id })}
          data-testid="front-sell"
        >
          Sell
        </Button>
      </Group>
    </Stack>
  );
}

function BuyFrontForm({
  books,
  plazaName,
  act,
  busy,
}: {
  books: BooksData;
  plazaName: (id: number) => string;
  act: Act;
  busy: boolean;
}) {
  const [type, setType] = useState<string | null>(books.front_types[0]?.key ?? null);
  const option = books.front_types.find((t) => t.key === type);
  const [plaza, setPlaza] = useState<string | null>(null);
  const plazas = option?.plaza_ids ?? [];
  const chosen = plaza && plazas.includes(Number(plaza)) ? plaza : null;
  return (
    <Stack gap={6} data-testid="buy-front-form">
      <Text size="sm" fw={600}>
        Buy a front
      </Text>
      <Select
        label="Type"
        data={books.front_types.map((t) => ({
          value: t.key,
          label: `${t.name} (${formatMoney(t.price_cents)})`,
        }))}
        value={type}
        onChange={setType}
        allowDeselect={false}
        data-testid="buy-front-type"
      />
      {option && (
        <Text size="xs" c="dimmed">
          {option.description} Revenue {formatMoney(option.revenue_cents)} a month; fee{' '}
          {pct(option.fee_bp)}, leakage {pct(option.leakage_bp)}.
        </Text>
      )}
      <Select
        label="Plaza"
        data={plazas.map((id) => ({ value: String(id), label: plazaName(id) }))}
        value={chosen}
        onChange={setPlaza}
        placeholder={plazas.length ? 'Choose a plaza' : 'No held plaza fits'}
        allowDeselect={false}
        data-testid="buy-front-plaza"
      />
      <Text size="xs" c="dimmed">
        Paid from clean cash; any shortfall comes from dirty cash through the front type&apos;s
        bridge, at its fee plus a premium.
      </Text>
      <Button
        size="xs"
        disabled={busy || !type || !chosen}
        onClick={() => {
          if (type && chosen)
            act({ kind: 'buy_front', front_type: type, plaza_id: Number(chosen) });
        }}
        data-testid="buy-front-submit"
      >
        Buy
      </Button>
    </Stack>
  );
}

function FinancierCard({
  financiers,
  loans,
  act,
  busy,
  explainLoan,
}: {
  financiers: Financier[];
  loans: Loan[];
  act: Act;
  busy: boolean;
  explainLoan: (id: number) => void;
}) {
  const [lender, setLender] = useState<string | null>(null);
  const [amount, setAmount] = useState<number>(10_000);
  const [repay, setRepay] = useState<Record<number, number>>({});
  const open = loans.filter((l) => l.status !== 'repaid');
  return (
    <Card withBorder data-testid="financiers">
      <Title order={4} mb="xs">
        Financiers and loans
      </Title>
      <Stack gap={4}>
        {financiers.map((f) => (
          <Group key={f.id} justify="space-between" wrap="nowrap" data-testid="financier-row">
            <Text size="sm">
              {f.name}{' '}
              <Text span size="xs" c="dimmed">
                {pct(f.rate_bp)} a month, {f.term_months} months; made {f.loans_made}, repaid{' '}
                {f.loans_repaid}, missed {f.missed}, defaults {f.defaults}
              </Text>
            </Text>
            <Text size="sm" className="tst-num" c={f.will_lend ? undefined : 'red'}>
              {f.will_lend ? `lends ${formatMoney(f.room_cents)}` : 'will not lend'}
            </Text>
          </Group>
        ))}
      </Stack>
      <Group align="flex-end" wrap="nowrap" mt="sm">
        <Select
          label="Borrow from"
          data={financiers
            .filter((f) => f.will_lend && f.room_cents > 0)
            .map((f) => ({ value: String(f.id), label: f.name }))}
          value={lender}
          onChange={setLender}
          allowDeselect={false}
          data-testid="borrow-financier"
        />
        <NumberInput
          label="Amount ($)"
          min={1}
          value={amount}
          onChange={(v) => setAmount(typeof v === 'number' ? v : 0)}
          data-testid="borrow-amount"
        />
        <Button
          size="xs"
          disabled={busy || !lender}
          onClick={() =>
            lender &&
            act({ kind: 'borrow', financier_id: Number(lender), amount_cents: cents(amount) })
          }
          data-testid="borrow-submit"
        >
          Borrow
        </Button>
      </Group>
      <Stack gap={6} mt="sm">
        {open.length === 0 && (
          <Text size="xs" c="dimmed">
            No loans outstanding.
          </Text>
        )}
        {open.map((l) => (
          <Stack key={l.id} gap={2} data-testid="loan-row">
            <Group justify="space-between" wrap="nowrap">
              <Text size="sm">
                Loan {l.id} from {l.financier_name}{' '}
                <ExplainButton
                  label={`loan ${l.id}`}
                  onClick={() => explainLoan(l.id)}
                  testId={`explain-loan-${l.id}`}
                />
                {l.status === 'defaulted' && (
                  <Badge ml={6} color="red" variant="light">
                    Defaulted
                  </Badge>
                )}
              </Text>
              <Text size="sm" className="tst-num" data-testid="loan-outstanding">
                {formatMoney(l.outstanding_cents)}
              </Text>
            </Group>
            <Text size="xs" c="dimmed">
              Next: {formatMoney(l.next_principal_cents)} + {formatMoney(l.next_interest_cents)}{' '}
              interest; {l.months_left} months left
            </Text>
            <Group align="flex-end" wrap="nowrap">
              <NumberInput
                size="xs"
                label="Repay ($)"
                min={1}
                value={repay[l.id] ?? dollars(l.outstanding_cents)}
                onChange={(v) => setRepay({ ...repay, [l.id]: typeof v === 'number' ? v : 0 })}
              />
              <Button
                size="xs"
                variant="light"
                disabled={busy}
                onClick={() =>
                  act({
                    kind: 'repay',
                    loan_id: l.id,
                    amount_cents: cents(repay[l.id] ?? dollars(l.outstanding_cents)),
                  })
                }
                data-testid={`repay-${l.id}`}
              >
                Repay
              </Button>
            </Group>
          </Stack>
        ))}
      </Stack>
    </Card>
  );
}

function LeaderCard({
  books,
  act,
  busy,
  explain,
}: {
  books: BooksData;
  act: Act;
  busy: boolean;
  explain: () => void;
}) {
  const [amount, setAmount] = useState<number>(1_000);
  return (
    <Card withBorder data-testid="leader-account">
      <Title order={4} mb="xs">
        The leader&apos;s account
      </Title>
      <Money
        label="Lawful wealth"
        value={books.leader_account_cents}
        onExplain={explain}
        testId="leader-wealth"
      />
      <Group align="flex-end" wrap="nowrap" mt="xs">
        <NumberInput
          label="Amount ($)"
          min={1}
          value={amount}
          onChange={(v) => setAmount(typeof v === 'number' ? v : 0)}
          data-testid="leader-amount"
        />
        <Button
          size="xs"
          disabled={busy}
          onClick={() => act({ kind: 'pay_leader', amount_cents: cents(amount) })}
          data-testid="pay-leader"
        >
          Pay the leader
        </Button>
        <Button
          size="xs"
          variant="light"
          disabled={busy}
          onClick={() => act({ kind: 'pay_back', amount_cents: cents(amount) })}
          data-testid="pay-back"
        >
          Pay back
        </Button>
      </Group>
    </Card>
  );
}

export function BooksScreen() {
  const { slug = '' } = useParams();
  const books = useBooks(slug);
  const map = useMap(slug);
  const action = useBooksAction(slug);
  const [selected, setSelected] = useState<number | null>(null);
  const [explain, setExplain] = useState<ExplainTarget | null>(null);
  const fronts = useMemo(() => books.data?.fronts ?? [], [books.data]);
  const columns = useMemo(
    () =>
      frontHelper.columns([
        frontHelper.accessor('id', { header: 'Front' }),
        frontHelper.accessor('type_name', { header: 'Type' }),
        frontHelper.accessor('plaza_name', { header: 'Plaza' }),
        frontHelper.accessor('revenue_cents', {
          header: 'Revenue',
          cell: ({ getValue }) => <span className="tst-num">{formatMoney(getValue())}</span>,
        }),
        frontHelper.accessor('planned_cents', {
          header: 'Planned',
          cell: ({ getValue }) => <span className="tst-num">{formatMoney(getValue())}</span>,
        }),
        frontHelper.accessor('ceiling_cents', {
          header: 'Ceiling',
          cell: ({ getValue }) => <span className="tst-num">{formatMoney(getValue())}</span>,
        }),
        frontHelper.accessor('capacity_used_bp', {
          header: 'Used',
          cell: ({ getValue }) => <span className="tst-num">{pct(getValue())}</span>,
        }),
        frontHelper.accessor('exposure_band', { header: 'Exposure' }),
        frontHelper.accessor((f) => (f.frozen ? 'frozen' : ''), { id: 'frozen', header: '' }),
      ]),
    [],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: fronts,
    getRowId: (row) => String(row.id),
  });
  if (books.isPending) return <Loading />;
  if (!books.data) return <LoadError title="Books" error={books.error} />;
  const b = books.data;
  const current = fronts.find((f) => f.id === selected) ?? fronts[0];
  const plazaName = (id: number) =>
    map.data?.plazas.find((p) => p.id === id)?.name ?? `Plaza ${id}`;
  const act: Act = (body) => action.mutate(body);
  const busy = action.isPending;
  return (
    <>
      <AreaOwner slug={slug} area="laundering" /> {/* PL-M17 */}
      <Title order={2} mb="xs">
        Books
      </Title>
      <Text size="sm" c="dimmed" mb="md">
        Figures for {b.date_label}. Laundered {formatMoney(b.laundered_cents)} of{' '}
        {formatMoney(b.capacity_cents)} capacity (
        <span data-testid="capacity-used">{pct(b.capacity_used_bp)}</span>); fees and leakage{' '}
        {formatMoney(b.fees_and_leakage_cents)}
        {b.months_of_cash_tenths != null &&
          `; ${(b.months_of_cash_tenths / 10).toFixed(1)} months of dirty cash`}
        .
      </Text>
      {action.error && (
        <Alert color="red" mb="md" data-testid="books-error">
          {action.error.message}
        </Alert>
      )}
      <SimpleGrid cols={2} mb="md">
        <BookCard
          book={b.dirty}
          explain={(a) =>
            setExplain(
              a.code === INVENTORY_ACCOUNT
                ? { kind: 'inventory' }
                : { kind: 'account', code: a.code, name: a.name },
            )
          }
        />
        <BookCard
          book={b.clean}
          explain={(a) => setExplain({ kind: 'account', code: a.code, name: a.name })}
        />
      </SimpleGrid>
      <Title order={3} mb="xs">
        Fronts
      </Title>
      <Group align="flex-start" wrap="nowrap" mb="md">
        <Card withBorder p={0} style={{ flex: 1 }}>
          <DataTable
            table={table}
            label="Fronts"
            rowTestId="front-row"
            empty="No fronts. Buy one in a plaza you hold."
            selectedRowId={current ? String(current.id) : undefined}
            rowProps={(row) => ({
              onClick: () => setSelected(row.id),
              onKeyDown: (e) => {
                if (e.key === 'Enter') setSelected(row.id);
              },
              tabIndex: 0,
              style: { cursor: 'pointer' },
            })}
          />
        </Card>
        <Stack gap="md" w={360}>
          {current && (
            <Card withBorder>
              <FrontPanel
                key={`${current.id}-${current.planned_cents}`}
                front={current}
                act={act}
                busy={busy}
                explain={(what) => setExplain({ kind: 'front', id: current.id, what })}
              />
            </Card>
          )}
          <Card withBorder>
            <BuyFrontForm books={b} plazaName={plazaName} act={act} busy={busy} />
          </Card>
        </Stack>
      </Group>
      <SimpleGrid cols={2}>
        <FinancierCard
          financiers={b.financiers}
          loans={b.loans}
          act={act}
          busy={busy}
          explainLoan={(id) => setExplain({ kind: 'loan', id })}
        />
        <Stack gap="md">
          <LeaderCard
            books={b}
            act={act}
            busy={busy}
            explain={() =>
              setExplain({ kind: 'account', code: 'C1300_leader_account', name: 'Leader account' })
            }
          />
          <Card withBorder data-testid="pay-owed">
            <Title order={4} mb="xs">
              Pay owed
            </Title>
            <Money
              label="Owed to members"
              value={b.pay_owed_cents}
              onExplain={() => setExplain({ kind: 'owed' })}
              testId="pay-owed-total"
            />
            {b.pay_owed.map((o) => (
              <Text size="xs" c="dimmed" key={o.person_id}>
                {o.name}: {formatMoney(o.owed_cents)} ({o.months_owed} months)
              </Text>
            ))}
            <Text size="xs" c="dimmed" mt="xs">
              Theft risk this month on the dirty cash held: {pct(b.theft_chance_bp)}.
            </Text>
          </Card>
        </Stack>
      </SimpleGrid>
      {explain?.kind === 'account' && (
        <AccountExplainDrawer
          slug={slug}
          code={explain.code}
          name={explain.name}
          onClose={() => setExplain(null)}
        />
      )}
      {explain?.kind === 'front' && (
        <FrontExplainDrawer
          slug={slug}
          frontId={explain.id}
          what={explain.what}
          onClose={() => setExplain(null)}
        />
      )}
      {explain?.kind === 'loan' && (
        <LoanExplainDrawer slug={slug} loanId={explain.id} onClose={() => setExplain(null)} />
      )}
      {explain?.kind === 'owed' && (
        <PayOwedExplainDrawer slug={slug} onClose={() => setExplain(null)} />
      )}
      {explain?.kind === 'inventory' && (
        <InventoryExplainDrawer slug={slug} onClose={() => setExplain(null)} />
      )}
    </>
  );
}
