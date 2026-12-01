// The territory map (PL-M0b spike): plazas and edges from plazas.yaml, read-only. One tab stop;
// the arrow keys move to the nearest plaza in that direction, Home and End to the first and
// last. Control, holders and contests arrive with PL-M3a.
import { Badge, Button, Card, Group, Stack, Text, Title } from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState, type KeyboardEvent } from 'react';
import { useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { LoadError, Loading } from '../core/components/ScreenState';
import { useMap, type MapPlaza } from '../lib/api';
import { labelSides, moveSelection, placePoints } from '../lib/mapNav';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';

const WIDTH = 640;
const HEIGHT = 660;
const MARGIN = 30;
const LABEL_PX_PER_CHAR = 5.6; // the 10px label font's average glyph width
const KIND_LABEL: Readonly<Record<string, string>> = {
  district: 'District',
  crossing: 'Border crossing',
  port: 'Port',
  corridor: 'Corridor segment',
};
const ZONE_COLOUR: Readonly<Record<string, string>> = {
  producing_region: 'var(--tst-good)',
  transit_corridor: 'var(--tst-warn)',
  consumer_market: 'var(--tst-accent)',
};
const helper = createColumnHelper<GameTableFeatures, MapPlaza>();

function Marker({ kind, x, y, colour }: { kind: string; x: number; y: number; colour: string }) {
  if (kind === 'crossing') {
    const r = 8;
    return (
      <polygon points={`${x},${y - r} ${x + r},${y} ${x},${y + r} ${x - r},${y}`} fill={colour} />
    );
  }
  if (kind === 'port') return <rect x={x - 6} y={y - 6} width={12} height={12} fill={colour} />;
  if (kind === 'corridor')
    return <circle cx={x} cy={y} r={5} fill="var(--tst-panel)" stroke={colour} strokeWidth={2} />;
  return <circle cx={x} cy={y} r={6} fill={colour} />;
}

export function TerritoryScreen() {
  const { slug = '' } = useParams();
  const map = useMap(slug);
  const [selected, setSelected] = useState<number | null>(null);
  const plazas = useMemo(() => map.data?.plazas ?? [], [map.data]);
  const placed = useMemo(() => placePoints(plazas, WIDTH, HEIGHT, MARGIN), [plazas]);
  const at = useMemo(() => new Map(placed.map((p) => [p.id, p])), [placed]);
  const sides = useMemo(
    () =>
      labelSides(
        placed.map((p, i) => ({ ...p, labelWidth: plazas[i].name.length * LABEL_PX_PER_CHAR })),
        WIDTH,
      ),
    [placed, plazas],
  );
  const byId = useMemo(() => new Map(plazas.map((p) => [p.id, p])), [plazas]);
  const zoneName = useMemo(
    () => new Map((map.data?.zones ?? []).map((z) => [z.id, z.name])),
    [map.data],
  );
  const columns = useMemo(
    () =>
      helper.columns([
        helper.accessor('id', { header: 'Id' }),
        helper.accessor('name', { header: 'Plaza' }),
        helper.accessor('kind', { header: 'Kind', cell: ({ getValue }) => KIND_LABEL[getValue()] }),
        helper.accessor('zone', {
          header: 'Zone',
          cell: ({ getValue }) => zoneName.get(getValue()) ?? getValue(),
        }),
        helper.accessor('state', { header: 'State' }),
      ]),
    [zoneName],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: plazas,
    getRowId: (row) => String(row.id),
  });

  if (map.isPending) return <Loading />;
  if (!map.data) return <LoadError title="Territory map" error={map.error} />;
  const current = byId.get(selected ?? plazas[0]?.id ?? -1);

  function onKeyDown(event: KeyboardEvent<SVGSVGElement>) {
    if (!current) return;
    const next = moveSelection(placed, current.id, event.key);
    if (next === null) return;
    event.preventDefault();
    setSelected(next);
  }

  return (
    <>
      <Title order={2} mb="md">
        Territory map
      </Title>
      <Group align="flex-start" wrap="wrap" gap="md">
        <Card withBorder p={0}>
          <svg
            width={WIDTH}
            height={HEIGHT}
            viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
            tabIndex={0}
            role="listbox"
            aria-label="Territory map: arrow keys move between plazas"
            aria-activedescendant={current ? `plaza-${current.id}` : undefined}
            onKeyDown={onKeyDown}
            data-testid="territory-map"
            style={{ display: 'block', background: 'var(--tst-bg)', outlineOffset: -2 }}
          >
            {map.data.edges.map((e) => {
              const a = at.get(e.a);
              const b = at.get(e.b);
              if (!a || !b) return null;
              const lit = current !== undefined && (e.a === current.id || e.b === current.id);
              return (
                <line
                  key={`${e.a}-${e.b}`}
                  x1={a.x}
                  y1={a.y}
                  x2={b.x}
                  y2={b.y}
                  stroke={lit ? 'var(--tst-text-2)' : 'var(--tst-border)'}
                  strokeWidth={lit ? 2 : 1.5}
                  data-testid="map-edge"
                />
              );
            })}
            {plazas.map((p) => {
              const pos = at.get(p.id);
              if (!pos) return null;
              const isSelected = current?.id === p.id;
              return (
                <g
                  key={p.id}
                  id={`plaza-${p.id}`}
                  role="option"
                  aria-selected={isSelected}
                  aria-label={`${p.name}, ${KIND_LABEL[p.kind] ?? p.kind}`}
                  data-testid="map-plaza"
                  data-plaza-key={p.key}
                  onClick={() => setSelected(p.id)}
                  style={{ cursor: 'pointer' }}
                >
                  {isSelected && (
                    <circle
                      cx={pos.x}
                      cy={pos.y}
                      r={12}
                      fill="none"
                      stroke="var(--tst-text)"
                      strokeWidth={2}
                    />
                  )}
                  <Marker kind={p.kind} x={pos.x} y={pos.y} colour={ZONE_COLOUR[p.zone]} />
                  <text
                    x={sides.get(p.id) === 'end' ? pos.x - 10 : pos.x + 10}
                    textAnchor={sides.get(p.id)}
                    y={pos.y + 4}
                    fontSize={10}
                    fontWeight={isSelected ? 700 : 400}
                    fill={isSelected ? 'var(--tst-text)' : 'var(--tst-muted)'}
                  >
                    {p.name}
                  </text>
                </g>
              );
            })}
          </svg>
        </Card>
        <Stack gap="md" w={300}>
          <Card withBorder data-testid="plaza-panel">
            {current && (
              <Stack gap={6}>
                <Text fw={600} size="lg" data-testid="plaza-name">
                  {current.name}
                </Text>
                <Group gap={6}>
                  <Badge variant="light" color="gray">
                    {KIND_LABEL[current.kind] ?? current.kind}
                  </Badge>
                  <Badge variant="light" style={{ color: ZONE_COLOUR[current.zone] }}>
                    {zoneName.get(current.zone) ?? current.zone}
                  </Badge>
                </Group>
                <Text size="sm" c="dimmed">
                  {current.state}, {current.country === 'US' ? 'United States' : 'Mexico'}
                </Text>
                <Text size="sm" mt="xs">
                  Neighbours
                </Text>
                <Group gap={6}>
                  {current.neighbours.map((n) => (
                    <Button
                      key={n}
                      size="compact-xs"
                      variant="default"
                      onClick={() => setSelected(n)}
                      data-testid="plaza-neighbour"
                    >
                      {byId.get(n)?.name ?? n}
                    </Button>
                  ))}
                </Group>
                <Text size="xs" c="dimmed" mt="xs">
                  Holders, control and contests arrive with the territory system.
                </Text>
              </Stack>
            )}
          </Card>
          <Card withBorder>
            <Text size="sm" fw={600} mb={6}>
              Legend
            </Text>
            {(map.data.zones ?? []).map((z) => (
              <Text key={z.id} size="xs" style={{ color: ZONE_COLOUR[z.id] }}>
                ● {z.name}
              </Text>
            ))}
            <Text size="xs" c="dimmed" mt={6}>
              ● district · ◆ crossing · ■ port · ○ corridor segment
            </Text>
            <Text size="xs" c="dimmed" mt={6}>
              Focus the map, then use the arrow keys; Home and End jump to the first and last plaza.
            </Text>
          </Card>
        </Stack>
      </Group>
      <Card withBorder mt="md" p={0}>
        <DataTable
          table={table}
          label="Plazas"
          rowTestId="plaza-row"
          selectedRowId={current ? String(current.id) : undefined}
          rowProps={(row) => ({ onClick: () => setSelected(row.id), style: { cursor: 'pointer' } })}
        />
      </Card>
    </>
  );
}
