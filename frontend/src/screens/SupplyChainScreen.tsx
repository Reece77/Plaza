// The Supply chain (spec 7, 17; PL-M3b): products, process families, precursors and reagent
// categories as data linked by "requires" and "accepts", never "how" (ADR PL-0008). One tab
// stop on the graph: the arrow keys move within and across its three columns, Home and End
// to the first and last node. The panel shows the selected node's values and, for an input,
// its suppliers with their delivery record (reliability is never shown: it is hidden).
// PL-M7c: a plant input sits with the precursors; an imported product's "Imports" node opens
// the producers panel (record, offer, lane and plaza, landed cost, Buy).
// PL-M12: a precursor shows its era and the controls on it; the Substitution race panel lists
// each product's families once a control has prompted one.
import { Badge, Button, Card, Group, Stack, Text, Title } from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState, type KeyboardEvent } from 'react';
import { Link, useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { ImportsPanel } from '../components/ImportsPanel';
import { NodeEra, SubstitutionRace } from '../components/PrecursorEras';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoney } from '../core/lib/format';
import { useSupplyChain, type SupplyChain } from '../lib/api';
import {
  COLUMN_X,
  IMPORT_PREFIX,
  ROW_PX,
  TOP_PX,
  layoutGraph,
  moveInGraph,
  neighboursOf,
} from '../lib/supplyGraph';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';
import { AreaOwner } from '../components/AreaOwner';

type Supplier = SupplyChain['nodes'][number]['suppliers'][number];

const NODE_W = 200;
const NODE_H = 24;
const WIDTH = COLUMN_X[2] + NODE_W + 20;
const COLUMN_TITLES = ['Inputs', 'Process families', 'Products'];
const KIND_COLOUR: Readonly<Record<string, string>> = {
  precursor: 'var(--tst-warn)',
  plant_input: 'var(--tst-warn)',
  category: 'var(--tst-muted)',
  family: 'var(--tst-accent)',
  import: 'var(--tst-accent)',
  product: 'var(--tst-good)',
};
const pct = (bp: number | null | undefined) => (bp == null ? '—' : `${Math.round(bp / 100)}%`);
const helper = createColumnHelper<GameTableFeatures, Supplier>();

function Row({ label, value, testId }: { label: string; value: string; testId?: string }) {
  return (
    <Group justify="space-between" wrap="nowrap">
      <Text size="sm" c="dimmed">
        {label}
      </Text>
      <Text size="sm" className="tst-num" ta="right" data-testid={testId}>
        {value}
      </Text>
    </Group>
  );
}

function Suppliers({ suppliers }: { suppliers: Supplier[] }) {
  const columns = useMemo(
    () =>
      helper.columns([
        helper.accessor('name', { header: 'Supplier' }),
        helper.accessor('price_bp', {
          header: 'Price',
          cell: ({ getValue }) => <span className="tst-num">{pct(getValue())}</span>,
        }),
        helper.accessor('months_ordered', {
          header: 'Months',
          cell: ({ getValue }) => <span className="tst-num">{getValue()}</span>,
        }),
        helper.accessor('delivered_bp', {
          header: 'Delivered',
          cell: ({ getValue }) => <span className="tst-num">{pct(getValue())}</span>,
        }),
        helper.accessor('trading', {
          header: 'Trading',
          cell: ({ getValue, row }) =>
            getValue() ? 'Yes' : row.original.left ? 'Stopped' : 'Not yet',
        }),
      ]),
    [],
  );
  const table = useTable({ features: gameTableFeatures, columns, data: suppliers });
  return <DataTable table={table} label="Suppliers" rowTestId="supplier-row" />;
}

const INPUT_LABEL: Readonly<Record<string, string>> = {
  precursor: 'Precursor',
  plant_input: 'Plant input',
  category: 'Reagent category',
};

function Panel({ slug, chain, nodeKey }: { slug: string; chain: SupplyChain; nodeKey: string }) {
  if (nodeKey.startsWith(IMPORT_PREFIX)) {
    const imported = chain.products.find((p) => p.key === nodeKey.slice(IMPORT_PREFIX.length));
    return (
      <Stack gap={4}>
        <Text fw={600} size="lg" data-testid="chain-node-name">
          Imports: {imported?.name}
        </Text>
        <ImportsPanel slug={slug} />
      </Stack>
    );
  }
  const product = chain.products.find((p) => p.key === nodeKey);
  const family = chain.families.find((f) => f.key === nodeKey);
  const input = chain.nodes.find((n) => n.key === nodeKey);
  const name = (key: string) =>
    [...chain.products, ...chain.families, ...chain.nodes].find((n) => n.key === key)?.name ?? key;
  if (product)
    return (
      <Stack gap={4}>
        <Text fw={600} size="lg" data-testid="chain-node-name">
          {product.name}
        </Text>
        <Badge variant="light" color={product.traded ? 'teal' : 'gray'}>
          {product.traded ? 'Traded' : `From ${product.unlock_label}`}
        </Badge>
        <Row label="Margin" value={product.margin_band} />
        <Row label="Bulk (1-5)" value={String(product.bulk)} />
        <Row label="Heat (1-5)" value={String(product.heat)} />
        <Row label="Supply" value={product.supply === 'imported' ? 'Imported' : 'Produced'} />
        <Row label="Requires" value={product.requires.map(name).join(', ') || 'Nothing'} />
      </Stack>
    );
  if (family)
    return (
      <Stack gap={4}>
        <Text fw={600} size="lg" data-testid="chain-node-name">
          {family.name}
        </Text>
        <Badge variant="light" color={family.open ? 'teal' : 'gray'}>
          {family.open ? 'Open' : `From ${family.available_label}`}
        </Badge>
        <Text size="sm">{family.era}</Text>
        <Row label="Makes" value={name(family.product)} />
        <Row label="Accepts" value={family.accepts.map(name).join(', ') || 'No precursor'} />
        <Row label="Cost" value={pct(family.cost_bp)} />
        <Row label="Quality ceiling" value={pct(family.quality_ceiling_bp)} />
        <Row label="Heat (1-5)" value={String(family.heat)} />
      </Stack>
    );
  if (input)
    return (
      <Stack gap={4}>
        <Text fw={600} size="lg" data-testid="chain-node-name">
          {input.name}
        </Text>
        <Badge variant="light" color={input.node_kind === 'category' ? 'gray' : 'yellow'}>
          {INPUT_LABEL[input.node_kind]}
        </Badge>
        {input.control_list && (
          <Text size="xs" c="dimmed" data-testid="chain-control-list">
            {input.control_list}
          </Text>
        )}
        <Row label="Source region" value={input.source_region} />
        <Row label="Cost a unit" value={formatMoney(input.cost_cents)} />
        {input.node_kind !== 'category' && (
          <Row label="Scheduling risk" value={pct(input.scheduling_risk_bp)} />
        )}
        <Row label="Tracking (1-5)" value={String(input.tracking)} />
        {input.substitutes.length > 0 && (
          <Row label="Substitutes" value={input.substitutes.map(name).join(', ')} />
        )}
        {input.era && <NodeEra slug={slug} node={input} era={input.era} />}
        <Text size="sm" fw={600} mt="sm">
          Suppliers
        </Text>
        <Suppliers suppliers={input.suppliers} />
      </Stack>
    );
  return null;
}

export function SupplyChainScreen() {
  const { slug = '' } = useParams();
  const chain = useSupplyChain(slug);
  const graph = useMemo(
    () => (chain.data ? layoutGraph(chain.data) : { nodes: [], edges: [] }),
    [chain.data],
  );
  const [selected, setSelected] = useState<string | null>(null);
  if (chain.isPending) return <Loading />;
  if (!chain.data) return <LoadError title="Supply chain" error={chain.error} />;
  const current = selected ?? graph.nodes[0]?.key ?? '';
  const near = neighboursOf(graph.edges, current);
  const at = new Map(graph.nodes.map((n) => [n.key, n]));
  const rows = Math.max(...[0, 1, 2].map((c) => graph.nodes.filter((n) => n.column === c).length));
  const height = TOP_PX + rows * ROW_PX + 10;

  function onKeyDown(event: KeyboardEvent<SVGSVGElement>) {
    const next = moveInGraph(graph.nodes, current, event.key);
    if (next === null) return;
    event.preventDefault();
    setSelected(next);
  }

  return (
    <>
      <AreaOwner slug={slug} area="production" /> {/* PL-M17 */}
      <Group justify="space-between" mb="md">
        <Title order={2}>Supply chain</Title>
        <Button
          component={Link}
          to={`/game/${slug}/sitdowns?about=supplier`}
          size="xs"
          variant="light"
          data-testid="supply-sitdown"
        >
          Sit down over a price
        </Button>
      </Group>
      <Group align="flex-start" wrap="nowrap">
        <Card withBorder p="xs" style={{ overflowX: 'auto' }}>
          <svg
            width={WIDTH}
            height={height}
            role="application"
            aria-label="Supply chain graph: arrow keys move between nodes"
            tabIndex={0}
            onKeyDown={onKeyDown}
            data-testid="chain-graph"
          >
            {COLUMN_TITLES.map((t, i) => (
              <text key={t} x={COLUMN_X[i]} y={14} fontSize={11} fill="var(--tst-muted)">
                {t}
              </text>
            ))}
            {graph.edges.map((e) => {
              const a = at.get(e.from);
              const b = at.get(e.to);
              if (!a || !b) return null;
              const lit = e.from === current || e.to === current;
              return (
                <line
                  key={`${e.from}-${e.to}`}
                  x1={a.x + NODE_W}
                  y1={a.y + NODE_H / 2}
                  x2={b.x}
                  y2={b.y + NODE_H / 2}
                  stroke={lit ? 'var(--tst-text)' : 'var(--tst-rule)'}
                  strokeDasharray={e.kind === 'accepts' ? '4 3' : undefined}
                  data-testid="chain-edge"
                />
              );
            })}
            {graph.nodes.map((n) => {
              const isSelected = n.key === current;
              return (
                <g
                  key={n.key}
                  onClick={() => setSelected(n.key)}
                  style={{ cursor: 'pointer' }}
                  data-testid="chain-node"
                  data-key={n.key}
                >
                  <rect
                    x={n.x}
                    y={n.y}
                    width={NODE_W}
                    height={NODE_H}
                    rx={4}
                    fill="var(--tst-surface, transparent)"
                    stroke={KIND_COLOUR[n.kind]}
                    strokeWidth={isSelected ? 3 : near.has(n.key) ? 2 : 1}
                  />
                  <text
                    x={n.x + 8}
                    y={n.y + 16}
                    fontSize={11}
                    fontWeight={isSelected ? 700 : 400}
                    fill={isSelected ? 'var(--tst-text)' : 'var(--tst-muted)'}
                  >
                    {n.name}
                  </text>
                </g>
              );
            })}
          </svg>
        </Card>
        <Stack gap="md" w={current.startsWith(IMPORT_PREFIX) ? 640 : 360}>
          <Card withBorder data-testid="chain-panel">
            <Panel slug={slug} chain={chain.data} nodeKey={current} />
          </Card>
          {chain.data.race.length > 0 && <SubstitutionRace slug={slug} race={chain.data.race} />}
          <Card withBorder>
            <Text size="xs" c="dimmed">
              A solid line is &quot;requires&quot;; a dashed line is a precursor a family accepts.
              Focus the graph, then use the arrow keys; Home and End jump to the first and last
              node.
            </Text>
          </Card>
        </Stack>
      </Group>
    </>
  );
}
