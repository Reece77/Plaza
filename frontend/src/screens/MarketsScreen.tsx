// Markets (spec 6, 17; PL-M3b): each market's products last month, with demand, the share
// sold, price, quality, stock on hand and the sell cap, Explain for the margin a lot, and the
// last twelve months' sales. Every number comes from the API; this screen only formats it.
import { Alert, Button, Card, Group, NumberInput, Stack, Text, Title } from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState } from 'react';
import { useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { ExplainButton, MarginExplainDrawer } from '../components/SupplyExplain';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoney } from '../core/lib/format';
import { useMarkets, useSupplyAction, type Market, type MarketProduct } from '../lib/api';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';

type Month = MarketProduct['history'][number];

const pct = (bp: number) => `${(bp / 100).toFixed(1)}%`;
const helper = createColumnHelper<GameTableFeatures, MarketProduct>();
const monthHelper = createColumnHelper<GameTableFeatures, Month>();

function History({ months }: { months: Month[] }) {
  const columns = useMemo(
    () =>
      monthHelper.columns([
        monthHelper.accessor('date_label', { header: 'Month' }),
        monthHelper.accessor('lots_sold', {
          header: 'Lots sold',
          cell: ({ getValue }) => <span className="tst-num">{getValue()}</span>,
        }),
        monthHelper.accessor('price_cents', {
          header: 'Price a lot',
          cell: ({ getValue }) => <span className="tst-num">{formatMoney(getValue())}</span>,
        }),
        monthHelper.accessor('sales_cents', {
          header: 'Sales',
          cell: ({ getValue }) => <span className="tst-num">{formatMoney(getValue())}</span>,
        }),
      ]),
    [],
  );
  const table = useTable({ features: gameTableFeatures, columns, data: months });
  return (
    <DataTable
      table={table}
      label="Last twelve months"
      rowTestId="market-history-row"
      empty="No months played yet."
    />
  );
}

const SPARK_W = 240;
const SPARK_H = 40;

/** Lots sold over the last twelve months as a line (layout only: the values are the API's). */
function Sparkline({ months }: { months: Month[] }) {
  if (months.length === 0) return null;
  const top = Math.max(1, ...months.map((m) => m.lots_sold));
  const step = months.length > 1 ? SPARK_W / (months.length - 1) : 0;
  const points = months
    .map((m, i) => `${i * step},${SPARK_H - (m.lots_sold / top) * (SPARK_H - 4) - 2}`)
    .join(' ');
  return (
    <svg
      width={SPARK_W}
      height={SPARK_H}
      role="img"
      aria-label={`Lots sold, last ${months.length} months, up to ${top}`}
      data-testid="market-sparkline"
    >
      <polyline points={points} fill="none" stroke="var(--tst-accent)" strokeWidth={1.5} />
    </svg>
  );
}

function CapForm({
  product,
  onSet,
  busy,
}: {
  product: MarketProduct;
  onSet: (lots: number | null) => void;
  busy: boolean;
}) {
  const [cap, setCap] = useState<number | ''>(product.sell_cap ?? '');
  return (
    <Group align="flex-end" wrap="nowrap">
      <NumberInput
        label="Sell cap (lots a month; empty for none)"
        min={0}
        value={cap}
        onChange={(v) => setCap(typeof v === 'number' ? v : '')}
        data-testid="market-sell-cap"
      />
      <Button
        size="xs"
        disabled={busy}
        onClick={() => onSet(cap === '' ? null : cap)}
        data-testid="market-sell-cap-save"
      >
        Set
      </Button>
    </Group>
  );
}

function MarketCard({ slug, market }: { slug: string; market: Market }) {
  const action = useSupplyAction(slug);
  const [selected, setSelected] = useState<string>(market.products[0]?.product ?? '');
  const [margin, setMargin] = useState<MarketProduct | null>(null);
  const columns = useMemo(
    () =>
      helper.columns([
        helper.accessor('product_name', { header: 'Product' }),
        helper.accessor('demand_lots', {
          header: 'Demand',
          cell: ({ getValue, row }) => (
            <span className="tst-num">{row.original.traded ? getValue() : 'Not yet'}</span>
          ),
        }),
        helper.accessor('sold_lots', {
          header: 'Sold',
          cell: ({ getValue }) => <span className="tst-num">{getValue()}</span>,
        }),
        helper.accessor('share_bp', {
          header: 'Share',
          cell: ({ getValue }) => <span className="tst-num">{pct(getValue())}</span>,
        }),
        helper.accessor('price_cents', {
          header: 'Price a lot',
          cell: ({ getValue, row }) => (
            <span className="tst-num">
              {formatMoney(getValue())}{' '}
              {row.original.sold_lots > 0 && (
                <ExplainButton
                  label={`${row.original.product_name} margin`}
                  onClick={() => setMargin(row.original)}
                  testId={`explain-margin-${row.original.product}`}
                />
              )}
            </span>
          ),
        }),
        helper.accessor('quality_tier', { header: 'Quality' }),
        helper.accessor('revenue_cents', {
          header: 'Sales',
          cell: ({ getValue }) => <span className="tst-num">{formatMoney(getValue())}</span>,
        }),
        helper.accessor('stock_lots', {
          header: 'In stock',
          cell: ({ getValue }) => <span className="tst-num">{getValue()}</span>,
        }),
        helper.accessor('sell_cap', {
          header: 'Cap',
          cell: ({ getValue }) => <span className="tst-num">{getValue() ?? '—'}</span>,
        }),
      ]),
    [],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: market.products,
    getRowId: (row) => row.product,
  });
  const current = market.products.find((p) => p.product === selected);
  return (
    <Card withBorder data-testid="market-card">
      <Text fw={600} size="lg" mb="xs">
        {market.name}
      </Text>
      {action.error && (
        <Alert color="red" mb="sm" data-testid="markets-error">
          {action.error.message}
        </Alert>
      )}
      <DataTable
        table={table}
        label={`${market.name} products`}
        rowTestId="market-row"
        selectedRowId={selected}
        rowProps={(row) => ({
          onClick: () => setSelected(row.product),
          onKeyDown: (e) => {
            if (e.key === 'Enter') setSelected(row.product);
          },
          tabIndex: 0,
          style: { cursor: 'pointer' },
        })}
      />
      {current && (
        <Group align="flex-start" mt="md" wrap="nowrap">
          <Stack gap={4} style={{ flex: 1 }}>
            <Text size="sm" fw={600}>
              {current.product_name}: last twelve months
            </Text>
            <History months={current.history} />
          </Stack>
          <Stack gap={4} w={300}>
            <Sparkline months={current.history} />
            <Text size="sm" c="dimmed">
              Demand index {current.index ?? '—'} · quality preference{' '}
              {pct(current.quality_preference_bp)}
            </Text>
            <CapForm
              key={`${current.product}-${current.sell_cap}`}
              product={current}
              busy={action.isPending}
              onSet={(lots) =>
                action.mutate({ kind: 'set_sell_cap', product: current.product, lots })
              }
            />
          </Stack>
        </Group>
      )}
      {margin && (
        <MarginExplainDrawer
          slug={slug}
          market={market.key}
          product={margin.product}
          title={`${margin.product_name} in ${market.name}`}
          onClose={() => setMargin(null)}
        />
      )}
    </Card>
  );
}

export function MarketsScreen() {
  const { slug = '' } = useParams();
  const markets = useMarkets(slug);
  if (markets.isPending) return <Loading />;
  if (!markets.data) return <LoadError title="Markets" error={markets.error} />;
  return (
    <>
      <Title order={2} mb="md">
        Markets
      </Title>
      <Stack gap="md">
        {markets.data.map((m) => (
          <MarketCard key={m.key} slug={slug} market={m} />
        ))}
      </Stack>
    </>
  );
}
