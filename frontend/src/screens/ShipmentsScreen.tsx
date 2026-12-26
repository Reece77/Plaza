// Shipments (spec 8, ADR PL-0002; PL-M3c): named shipments in transit (the fixtures), their
// results once due (latest first), the month's flow by route, home stock, and dirty cash away
// from home. A shipment's outcome is not served before it is due; every number comes from the
// API and this screen only formats it.
import { Badge, Button, Card, Group, SimpleGrid, Stack, Text, Title } from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo } from 'react';
import { Link, useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { ImportShipmentsCard } from '../components/ImportsPanel';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoney } from '../core/lib/format';
import {
  useShipments,
  type Consignment,
  type FlowRow,
  type ShipmentResult,
  type ShipmentsData,
} from '../lib/api';
import { cargoLabel, outcomeOf } from '../lib/logistics';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';
import { AreaOwner } from '../components/AreaOwner';

const pct = (bp: number) => `${(bp / 100).toFixed(1)}%`;

const transitHelper = createColumnHelper<GameTableFeatures, Consignment>();
const resultHelper = createColumnHelper<GameTableFeatures, ShipmentResult>();
const flowHelper = createColumnHelper<GameTableFeatures, FlowRow>();

const num = (v: string | number) => <span className="tst-num">{v}</span>;

function InTransit({ rows }: { rows: Consignment[] }) {
  const columns = useMemo(
    () =>
      transitHelper.columns([
        transitHelper.accessor('id', { header: 'No.', cell: ({ getValue }) => num(getValue()) }),
        transitHelper.accessor('route_name', { header: 'Route' }),
        transitHelper.display({
          id: 'cargo',
          header: 'Cargo',
          cell: ({ row }) => cargoLabel(row.original),
        }),
        transitHelper.accessor('value_cents', {
          header: 'Value',
          cell: ({ getValue }) => num(formatMoney(getValue())),
        }),
        transitHelper.accessor('departed_label', { header: 'Left' }),
        transitHelper.accessor('due_label', {
          header: 'Due',
          cell: ({ getValue, row }) => (
            <>
              {getValue()}{' '}
              {row.original.delayed && (
                <Badge size="xs" color="yellow">
                  Delayed
                </Badge>
              )}
            </>
          ),
        }),
        transitHelper.accessor('crew_name', {
          header: 'Crew',
          cell: ({ getValue }) => getValue() ?? 'None',
        }),
      ]),
    [],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: rows,
    getRowId: (r) => String(r.id),
  });
  return (
    <DataTable
      table={table}
      label="Named shipments in transit"
      rowTestId="shipment-transit-row"
      empty="No named shipment is on the road."
    />
  );
}

function Results({ rows }: { rows: ShipmentResult[] }) {
  const columns = useMemo(
    () =>
      resultHelper.columns([
        resultHelper.accessor('id', { header: 'No.', cell: ({ getValue }) => num(getValue()) }),
        resultHelper.accessor('resolved_label', { header: 'Month' }),
        resultHelper.accessor('route_name', { header: 'Route' }),
        resultHelper.display({
          id: 'cargo',
          header: 'Cargo',
          cell: ({ row }) => cargoLabel(row.original),
        }),
        resultHelper.accessor('outcome', {
          header: 'Result',
          cell: ({ getValue }) => {
            const o = outcomeOf(getValue());
            return (
              <Badge color={o.color} variant="light" data-testid="shipment-outcome">
                {o.label}
              </Badge>
            );
          },
        }),
        resultHelper.display({
          id: 'lost',
          header: 'Lost',
          cell: ({ row }) =>
            num(
              row.original.kind === 'cash'
                ? formatMoney(row.original.lost_cents)
                : `${row.original.lost_lots} lots`,
            ),
        }),
        resultHelper.accessor('crew_name', {
          header: 'Crew',
          cell: ({ getValue }) => getValue() ?? 'None',
        }),
      ]),
    [],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: rows,
    getRowId: (r) => String(r.id),
  });
  return (
    <DataTable
      table={table}
      label="Results"
      rowTestId="shipment-result-row"
      empty="No named shipment has resolved yet."
    />
  );
}

function Flow({ rows }: { rows: FlowRow[] }) {
  const columns = useMemo(
    () =>
      flowHelper.columns([
        flowHelper.accessor('route_name', { header: 'Route' }),
        flowHelper.accessor('lots', {
          header: 'Lots left',
          cell: ({ getValue }) => num(getValue()),
        }),
        flowHelper.accessor('lost_lots', {
          header: 'Lots lost',
          cell: ({ getValue }) => num(getValue()),
        }),
        flowHelper.accessor('cash_cents', {
          header: 'Cash sent home',
          cell: ({ getValue }) => num(formatMoney(getValue())),
        }),
        flowHelper.accessor('cost_cents', {
          header: 'Haul, tolls and cash run',
          cell: ({ getValue }) => num(formatMoney(getValue())),
        }),
      ]),
    [],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: rows,
    getRowId: (r) => String(r.route_id),
  });
  return (
    <DataTable
      table={table}
      label="Flow by route"
      rowTestId="shipment-flow-row"
      empty="No route ran last month."
    />
  );
}

function Figure({ label, value, testId }: { label: string; value: string; testId?: string }) {
  return (
    <Stack gap={0}>
      <Text size="xs" c="dimmed">
        {label}
      </Text>
      <Text fw={600} className="tst-num" data-testid={testId}>
        {value}
      </Text>
    </Stack>
  );
}

export function ShipmentsSummary({ data }: { data: ShipmentsData }) {
  const threshold = data.cargo_threshold_cents;
  return (
    <SimpleGrid cols={{ base: 2, md: 4 }} spacing="sm">
      <Figure label="Stage" value={String(data.stage)} testId="shipments-stage" />
      <Figure
        label="Named above (cargo)"
        value={threshold === null ? 'Nothing named yet' : formatMoney(threshold)}
        testId="shipments-threshold"
      />
      <Figure label="Flat seizure rate (placeholder)" value={pct(data.flat_seizure_bp)} />
      <Figure label="Named this month" value={String(data.named_this_month)} />
      <Figure label="Lots shipped" value={String(data.lots_shipped)} testId="shipments-lots" />
      <Figure label="Lots lost" value={String(data.lots_lost)} />
      <Figure label="Logistics costs" value={formatMoney(data.cost_cents)} />
      <Figure
        label="Cash home"
        value={formatMoney(data.cash_home_cents)}
        testId="shipments-cash-home"
      />
      <Figure label="Cash lost" value={formatMoney(data.cash_lost_cents)} />
      <Figure label="Cash away from home" value={formatMoney(data.cash_away_cents)} />
      <Figure label="Of which on the road" value={formatMoney(data.cash_in_transit_cents)} />
      {data.cash_by_market.length > 1 && // PL-M14b
        data.cash_by_market.map((m) => (
          <Figure
            key={m.market}
            label={`Waiting in ${m.market}`}
            value={formatMoney(m.cents)}
            testId="shipments-market-cash"
          />
        ))}
      <Figure
        label="Home stock"
        value={
          data.home_stock.length === 0
            ? 'None'
            : data.home_stock.map((s) => `${s.lots} ${s.product}`).join(', ')
        }
      />
    </SimpleGrid>
  );
}

export function ShipmentsScreen() {
  const { slug = '' } = useParams();
  const shipments = useShipments(slug);
  if (shipments.isPending) return <Loading />;
  if (!shipments.data) return <LoadError title="Shipments" error={shipments.error} />;
  const data = shipments.data;
  const named = data.in_transit.filter((c) => c.named);
  const flowCount = data.in_transit.length - named.length;
  return (
    <>
      <AreaOwner slug={slug} area="logistics" /> {/* PL-M17 */}
      <Group justify="space-between" mb="md">
        <Title order={2}>Shipments</Title>
        <Button
          component={Link}
          to={`/game/${slug}/sitdowns?about=toll`}
          size="xs"
          variant="light"
          data-testid="shipments-sitdown"
        >
          Sit down over a toll
        </Button>
      </Group>
      <Stack gap="md">
        <Card withBorder>
          <ShipmentsSummary data={data} />
        </Card>
        <Card withBorder>
          <Group justify="space-between" mb="xs">
            <Text fw={600}>Fixtures: named shipments in transit</Text>
            <Text size="sm" c="dimmed">
              {flowCount} routine consignments also on the road
            </Text>
          </Group>
          <InTransit rows={named} />
        </Card>
        <Card withBorder>
          <Text fw={600} mb="xs">
            Results
          </Text>
          <Results rows={data.results} />
        </Card>
        <Card withBorder>
          <Text fw={600} mb="xs">
            Last month&apos;s flow
          </Text>
          <Flow rows={data.flow} />
        </Card>
        <Card withBorder>
          <ImportShipmentsCard slug={slug} />
        </Card>
      </Stack>
    </>
  );
}
