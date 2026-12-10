// PL-M7c: the producers panel, opened from the Supply chain's import node. Each producer's
// record (lots bought, delivered and lost; months paid on time and late), its late-payment
// step on prices and this month's offer; a lane and a delivery plaza to choose; the landed
// cost Explained as the API gives it (price, toll and a loss range, never the producer's
// hidden reliability); and Buy, behind a confirm. No game value is computed here.
import { Alert, Badge, Button, Group, Select, Stack, Text } from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState } from 'react';
import { formatMoney } from '../core/lib/format';
import {
  type ImportResult,
  type ImportStock,
  type ImportInTransit,
  useImports,
  useImportsAction,
  useLandedCost,
  type Imports,
  type LandedCost,
  type Producer,
} from '../lib/api';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';
import { DataTable } from './DataTable';

const helper = createColumnHelper<GameTableFeatures, Producer>();
const pct = (bp: number) => `${(bp / 100).toFixed(1)}%`;

function shown(value: number, unit: string): string {
  if (unit === 'cents') return formatMoney(value);
  if (unit === 'bp') return pct(value);
  if (unit === 'lots') return `${value} lots`;
  if (unit === 'months') return `${value} mo`;
  return String(value);
}

function status(p: Producer): string {
  if (p.refuses) return 'Refuses until paid';
  if (p.in_transit) return 'Delivery in transit';
  if (p.offer) return `Offers ${p.offer.lots} lots`;
  return 'No offer';
}

function ProducersTable({
  producers,
  selected,
  onSelect,
}: {
  producers: Producer[];
  selected: number | null;
  onSelect: (id: number) => void;
}) {
  const columns = useMemo(
    () =>
      helper.columns([
        helper.accessor('name', { header: 'Producer' }),
        helper.accessor('region', { header: 'Region' }),
        helper.accessor('lots_bought', {
          header: 'Bought',
          cell: ({ getValue }) => <span className="tst-num">{getValue()}</span>,
        }),
        helper.accessor('lots_delivered', {
          header: 'Delivered',
          cell: ({ getValue }) => <span className="tst-num">{getValue()}</span>,
        }),
        helper.accessor('lots_lost', {
          header: 'Lost',
          cell: ({ getValue }) => <span className="tst-num">{getValue()}</span>,
        }),
        helper.accessor('months_late', {
          header: 'Late months',
          cell: ({ getValue }) => <span className="tst-num">{getValue()}</span>,
        }),
        helper.accessor('owed_cents', {
          header: 'Owed',
          cell: ({ getValue }) => <span className="tst-num">{formatMoney(getValue())}</span>,
        }),
        helper.display({ id: 'status', header: 'Status', cell: ({ row }) => status(row.original) }),
      ]),
    [],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: producers,
    getRowId: (p) => String(p.id),
  });
  return (
    <DataTable
      table={table}
      label="Producers"
      rowTestId="producer-row"
      selectedRowId={selected === null ? undefined : String(selected)}
      rowProps={(p) => ({ onClick: () => onSelect(p.id), style: { cursor: 'pointer' } })}
    />
  );
}

function LandedCostBody({ data }: { data: LandedCost }) {
  return (
    <Stack gap={2} data-testid="landed-cost">
      {data.lines.map((l) => (
        <Group key={l.label} justify="space-between" wrap="nowrap">
          <Text size="sm">{l.label}</Text>
          <Text size="sm" className="tst-num">
            {shown(l.value, l.unit)}
          </Text>
        </Group>
      ))}
      <Group justify="space-between" style={{ borderTop: '1px solid var(--tst-rule)' }} pt={4}>
        <Text size="sm" fw={600}>
          Landed a lot
        </Text>
        <Text size="sm" fw={600} className="tst-num" data-testid="landed-cost-total">
          {formatMoney(data.per_lot_cents)}
        </Text>
      </Group>
      <Text size="xs" c="dimmed" data-testid="landed-cost-loss">
        Lots lost on the lane: {pct(data.loss_low_bp)} to {pct(data.loss_high_bp)}
      </Text>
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
  );
}

function BuyPanel({
  slug,
  imports,
  producer,
}: {
  slug: string;
  imports: Imports;
  producer: Producer;
}) {
  const act = useImportsAction(slug);
  const [lane, setLane] = useState<string | null>(null);
  const [plaza, setPlaza] = useState<string | null>(null);
  const [explain, setExplain] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const chosenLane = imports.lanes.find((l) => l.key === lane);
  const target =
    explain && lane && plaza ? { producerId: producer.id, lane, plazaId: Number(plaza) } : null;
  const landed = useLandedCost(slug, target);
  const offer = producer.offer;
  if (!offer)
    return (
      <Text size="sm" c="dimmed" data-testid="producer-no-offer">
        {producer.refuses
          ? `${producer.name} refuses to offer until its money is paid.`
          : `${producer.name} has no offer this month.`}
      </Text>
    );
  const buy = () => {
    if (lane && plaza)
      act.mutate({ kind: 'buy_import', producer_id: producer.id, lane, plaza_id: Number(plaza) });
    setConfirming(false);
  };
  return (
    <Stack gap="xs" data-testid="producer-offer">
      <Text size="sm">
        {producer.name} offers <b>{offer.lots} lots</b> at {formatMoney(offer.price_cents)} a lot,
        quality {pct(offer.quality_bp)}; paid a month after arrival, for lots that arrive.
      </Text>
      {producer.late_step_bp > 0 && (
        <Badge variant="light" color="orange">
          Late payment adds {pct(producer.late_step_bp)} to its prices
        </Badge>
      )}
      <Group align="flex-end">
        <Select
          label="Lane"
          data={imports.lanes.map((l) => ({
            value: l.key,
            label: `${l.name} (${l.transit_months} mo)`,
          }))}
          value={lane}
          onChange={(v) => {
            setLane(v);
            setPlaza(null);
          }}
          w={220}
          data-testid="import-lane"
        />
        <Select
          label="Delivered to"
          data={(chosenLane?.plazas ?? []).map((p) => ({
            value: String(p.plaza_id),
            label: `${p.name} (${p.status}${p.toll_bp ? `, toll ${pct(p.toll_bp)}` : ''})`,
          }))}
          value={plaza}
          onChange={setPlaza}
          disabled={!chosenLane}
          w={240}
          data-testid="import-plaza"
        />
      </Group>
      <Group>
        <Button
          variant="light"
          disabled={!lane || !plaza}
          onClick={() => setExplain(true)}
          data-testid="import-explain"
        >
          Explain landed cost
        </Button>
        <Button
          disabled={!lane || !plaza || producer.in_transit}
          onClick={() => setConfirming(true)}
          data-testid="import-buy"
        >
          Buy
        </Button>
      </Group>
      {landed.data && target && <LandedCostBody data={landed.data} />}
      {confirming && (
        <Group data-testid="import-confirm">
          <Text size="sm">
            Buy {offer.lots} lots from {producer.name}, delivered to{' '}
            {chosenLane?.plazas.find((p) => String(p.plaza_id) === plaza)?.name}?
          </Text>
          <Button size="compact-sm" onClick={buy} data-testid="import-confirm-yes">
            Confirm
          </Button>
          <Button size="compact-sm" variant="subtle" onClick={() => setConfirming(false)}>
            Cancel
          </Button>
        </Group>
      )}
      {act.error && (
        <Alert color="red" variant="light" data-testid="import-error">
          {act.error.message}
        </Alert>
      )}
      {act.isSuccess && (
        <Text size="sm" c="teal" data-testid="import-bought">
          Bought. The lots are on their way.
        </Text>
      )}
    </Stack>
  );
}

export function ImportsPanel({ slug }: { slug: string }) {
  const imports = useImports(slug);
  const [selected, setSelected] = useState<number | null>(null);
  if (imports.isPending) return <Text size="sm">Loading producers…</Text>;
  if (!imports.data)
    return (
      <Alert color="red" variant="light">
        {imports.error?.message ?? 'Producers could not be loaded'}
      </Alert>
    );
  const data = imports.data;
  const producer = data.producers.find((p) => p.id === selected) ?? null;
  return (
    <Stack gap="sm" data-testid="imports-panel">
      <Text size="sm">
        Owed to producers: <b className="tst-num">{formatMoney(data.owed_cents)}</b>; in transit:{' '}
        <b className="tst-num">{data.in_transit.reduce((n, c) => n + c.lots, 0)} lots</b>
      </Text>
      <ProducersTable producers={data.producers} selected={selected} onSelect={setSelected} />
      {producer ? (
        <BuyPanel key={producer.id} slug={slug} imports={data} producer={producer} />
      ) : (
        <Text size="sm" c="dimmed">
          Choose a producer to see its offer.
        </Text>
      )}
    </Stack>
  );
}

const stockHelper = createColumnHelper<GameTableFeatures, ImportStock>();
const transitHelper = createColumnHelper<GameTableFeatures, ImportInTransit>();

/** The Sites screen's imported section: lots waiting at delivery plazas, and in transit. */
export function ImportStockCard({ slug }: { slug: string }) {
  const imports = useImports(slug);
  const stockColumns = useMemo(
    () =>
      stockHelper.columns([
        stockHelper.accessor('plaza', { header: 'Plaza' }),
        stockHelper.accessor('lots', {
          header: 'Lots waiting',
          cell: ({ getValue }) => <span className="tst-num">{getValue()}</span>,
        }),
        stockHelper.accessor('quality_bp', {
          header: 'Quality',
          cell: ({ getValue }) => <span className="tst-num">{pct(getValue())}</span>,
        }),
      ]),
    [],
  );
  const transitColumns = useMemo(
    () =>
      transitHelper.columns([
        transitHelper.accessor('producer', { header: 'Producer' }),
        transitHelper.accessor('lane', { header: 'Lane' }),
        transitHelper.accessor('plaza', { header: 'To' }),
        transitHelper.accessor('lots', {
          header: 'Lots',
          cell: ({ getValue }) => <span className="tst-num">{getValue()}</span>,
        }),
        transitHelper.accessor('due_label', { header: 'Due' }),
      ]),
    [],
  );
  const stock = useTable({
    features: gameTableFeatures,
    columns: stockColumns,
    data: imports.data?.stock ?? [],
    getRowId: (r) => `${r.plaza_id}-${r.product}`,
  });
  const transit = useTable({
    features: gameTableFeatures,
    columns: transitColumns,
    data: imports.data?.in_transit ?? [],
    getRowId: (r) => String(r.id),
  });
  if (!imports.data?.enabled) return null;
  return (
    <Stack gap="xs" data-testid="import-stock">
      <Text fw={600}>Imported: {imports.data.product_name}</Text>
      <Text size="xs" c="dimmed">
        Bought from producers (Supply chain). Lots delivered to a port in the producing region join
        the home stock; lots delivered to a crossing wait there for a route that passes it.
      </Text>
      <DataTable
        table={stock}
        label="Import stock"
        rowTestId="import-stock-row"
        empty="No imported lots waiting."
      />
      <DataTable
        table={transit}
        label="Imports in transit"
        rowTestId="import-transit-row"
        empty="Nothing in transit."
      />
    </Stack>
  );
}

const resultHelper = createColumnHelper<GameTableFeatures, ImportResult>();

/** The Shipments screen's imports: deliveries in transit and resolved, from `/imports`. */
export function ImportShipmentsCard({ slug }: { slug: string }) {
  const imports = useImports(slug);
  const columns = useMemo(
    () =>
      resultHelper.columns([
        resultHelper.accessor('resolved_label', { header: 'Month' }),
        resultHelper.accessor('producer', { header: 'Producer' }),
        resultHelper.accessor('lane', { header: 'Lane' }),
        resultHelper.accessor('plaza', { header: 'To' }),
        resultHelper.accessor('lots', {
          header: 'Lots',
          cell: ({ getValue }) => <span className="tst-num">{getValue()}</span>,
        }),
        resultHelper.accessor('arrived_lots', {
          header: 'Arrived',
          cell: ({ getValue }) => <span className="tst-num">{getValue()}</span>,
        }),
        resultHelper.accessor('outcome', { header: 'Outcome' }),
      ]),
    [],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: imports.data?.results ?? [],
    getRowId: (r) => String(r.id),
  });
  if (!imports.data?.enabled) return null;
  return (
    <Stack gap="xs" data-testid="import-shipments">
      <Text fw={600}>Imports: {imports.data.product_name}</Text>
      <Text size="sm">
        In transit:{' '}
        <b className="tst-num">{imports.data.in_transit.reduce((n, c) => n + c.lots, 0)} lots</b> in{' '}
        {imports.data.in_transit.length} deliveries
      </Text>
      <DataTable
        table={table}
        label="Imports resolved"
        rowTestId="import-result-row"
        empty="No import has arrived yet."
      />
    </Stack>
  );
}
