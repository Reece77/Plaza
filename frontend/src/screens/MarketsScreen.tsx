// Markets (spec 6, 17; PL-M3b): each market's products last month, with demand, the share
// sold, price, quality, stock on hand and the sell cap, Explain for the margin a lot, and the
// last twelve months' sales. Every number comes from the API; this screen only formats it.
// PL-M7d: the cut level per product (applied from the next month's sales), the reputation
// band and the market's harm band, each with Explain; bands only, never a value.
// PL-M14b: one market at a time, by a selector once a second is open.
import {
  Alert,
  Badge,
  Button,
  Card,
  Group,
  NumberInput,
  SegmentedControl,
  Stack,
  Text,
  Title,
} from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState } from 'react';
import { useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { HarmExplainDrawer, ReputationExplainDrawer } from '../components/QualityExplain';
import { ExplainButton, MarginExplainDrawer } from '../components/SupplyExplain';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoney } from '../core/lib/format';
import {
  useMarketQuality,
  useMarkets,
  useSupplyAction,
  type CutLevel,
  type Market,
  type MarketProduct,
  type MarketQuality,
} from '../lib/api';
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

const CUT_LABELS: Readonly<Record<string, string>> = {
  none: 'None',
  light: 'Light',
  standard: 'Standard',
  heavy: 'Heavy',
};

/** PL-M7d: the cut control for one product (a level; its outcomes are in the margin's Explain). */
function CutControl({
  levels,
  level,
  onSet,
  busy,
  productName,
}: {
  levels: string[];
  level: string;
  onSet: (level: CutLevel) => void;
  busy: boolean;
  productName: string;
}) {
  return (
    <Stack gap={2}>
      <Text size="sm">Cut level for {productName}</Text>
      <SegmentedControl
        size="xs"
        disabled={busy}
        value={level}
        data={levels.map((l) => ({ value: l, label: CUT_LABELS[l] ?? l }))}
        onChange={(v) => onSet(v as CutLevel)}
        aria-label={`Cut level for ${productName}`}
        data-testid="market-cut"
      />
      <Text size="xs" c="dimmed">
        A cut sells more lots at a lower quality and price; reputation follows the quality sold.
      </Text>
    </Stack>
  );
}

function MarketCard({
  slug,
  market,
  quality,
}: {
  slug: string;
  market: Market;
  quality: MarketQuality | undefined;
}) {
  const action = useSupplyAction(slug);
  const [selected, setSelected] = useState<string>(market.products[0]?.product ?? '');
  const [margin, setMargin] = useState<MarketProduct | null>(null);
  const [reputation, setReputation] = useState<string | null>(null);
  const [harm, setHarm] = useState(false);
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
        helper.display({
          id: 'cut',
          header: 'Cut',
          cell: ({ row }) => {
            const r = quality?.products.find((p) => p.product === row.original.product);
            return <span data-testid="market-cut-level">{r ? CUT_LABELS[r.cut_level] : '—'}</span>;
          },
        }),
        helper.display({
          id: 'reputation',
          header: 'Reputation',
          cell: ({ row }) => {
            const r = quality?.products.find((p) => p.product === row.original.product);
            if (!r || !r.traded) return '—';
            return (
              <span data-testid={`market-reputation-${r.product}`}>
                {r.band} ({r.year}){' '}
                <ExplainButton
                  label={`${row.original.product_name} reputation`}
                  onClick={() => setReputation(r.product)}
                  testId={`explain-reputation-${r.product}`}
                />
              </span>
            );
          },
        }),
      ]),
    [quality],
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
      <Group justify="space-between" mb="xs">
        <Text fw={600} size="lg">
          {market.name}
        </Text>
        {quality && (
          <Group gap="xs">
            <Text size="sm">Harm</Text>
            <Badge variant="light" data-testid="market-harm-band">
              {quality.harm_band}
            </Badge>
            <Text size="xs" c="dimmed">
              {quality.harm_month} this month
            </Text>
            <ExplainButton
              label={`${market.name} harm`}
              onClick={() => setHarm(true)}
              testId="explain-harm"
            />
          </Group>
        )}
      </Group>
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
            {quality && current.traded && (
              <CutControl
                levels={quality.cut_levels}
                level={
                  quality.products.find((p) => p.product === current.product)?.cut_level ?? 'none'
                }
                busy={action.isPending}
                productName={current.product_name}
                onSet={(level) =>
                  action.mutate({
                    kind: 'set_cut',
                    market: market.key,
                    product: current.product,
                    level,
                  })
                }
              />
            )}
            <CapForm
              key={`${current.product}-${current.sell_cap}`}
              product={current}
              busy={action.isPending}
              onSet={(lots) =>
                action.mutate({
                  kind: 'set_sell_cap',
                  product: current.product,
                  lots,
                  market: market.key,
                })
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
      {reputation && (
        <ReputationExplainDrawer
          slug={slug}
          market={market.key}
          product={reputation}
          onClose={() => setReputation(null)}
        />
      )}
      {harm && <HarmExplainDrawer slug={slug} market={market.key} onClose={() => setHarm(false)} />}
    </Card>
  );
}

export function MarketsScreen() {
  const { slug = '' } = useParams();
  const markets = useMarkets(slug);
  const quality = useMarketQuality(slug); // PL-M7d
  const [chosen, setChosen] = useState<string | null>(null); // PL-M14b
  if (markets.isPending) return <Loading />;
  if (!markets.data) return <LoadError title="Markets" error={markets.error} />;
  const market = markets.data.find((m) => m.key === chosen) ?? markets.data[0];
  if (!market) return <LoadError title="Markets" error={markets.error} />;
  return (
    <>
      <Title order={2} mb="md">
        Markets
      </Title>
      <Stack gap="md">
        {markets.data.length > 1 && (
          <SegmentedControl
            value={market.key}
            onChange={setChosen}
            data={markets.data.map((m) => ({ value: m.key, label: m.name }))}
            aria-label="Market"
            data-testid="market-select"
            style={{ alignSelf: 'flex-start' }}
          />
        )}
        <MarketCard
          key={market.key}
          slug={slug}
          market={market}
          quality={quality.data?.find((q) => q.market === market.key)}
        />
      </Stack>
    </>
  );
}
