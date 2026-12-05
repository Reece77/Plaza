// Heat (spec 13.1, 14 and 17; ADR PL-0005; PL-M5a): the organisation's band and trend with
// Explain, the press, then people, sites and routes, each sortable by band with Explain on every
// row, and each held or claimed plaza's band. Heat is shown only as bands, trends and shares:
// the API sends no value and this screen computes none.
import { Button, Card, Group, SimpleGrid, Stack, Text, Title } from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState } from 'react';
import { useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { HeatBand, HeatExplainDrawer } from '../components/HeatExplain';
import { LoadError, Loading } from '../core/components/ScreenState';
import { useHeat, type HeatExplainTarget, type HeatRecord, type PlazaHeat } from '../lib/api';
import { bandRank, trendLabel } from '../lib/heat';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';

const recordHelper = createColumnHelper<GameTableFeatures, HeatRecord>();
const plazaHelper = createColumnHelper<GameTableFeatures, PlazaHeat>();

interface Opened {
  target: HeatExplainTarget;
  title: string;
}

const LEVEL_TITLE: Readonly<Record<string, string>> = {
  person: 'People',
  site: 'Sites',
  route: 'Routes',
};

function RecordTable({
  level,
  rows,
  onExplain,
}: {
  level: 'person' | 'site' | 'route';
  rows: HeatRecord[];
  onExplain: (o: Opened) => void;
}) {
  const columns = useMemo(
    () =>
      recordHelper.columns([
        recordHelper.accessor('name', { header: level === 'person' ? 'Member' : 'Name' }),
        recordHelper.accessor((r) => bandRank(r.band), {
          id: 'band',
          header: 'Band',
          cell: ({ row }) => <HeatBand band={row.original.band} />,
        }),
        recordHelper.accessor('month', {
          header: 'Month',
          cell: ({ getValue }) => trendLabel(getValue()),
        }),
        recordHelper.accessor('year', {
          header: 'Year',
          cell: ({ getValue }) => trendLabel(getValue()),
        }),
        recordHelper.display({
          id: 'explain',
          header: '',
          cell: ({ row }) => (
            <Button
              size="compact-xs"
              variant="subtle"
              data-testid={`heat-explain-${level}`}
              onClick={() =>
                onExplain({
                  target: { kind: level, id: row.original.id },
                  title: `Heat: ${row.original.name}`,
                })
              }
            >
              Explain
            </Button>
          ),
        }),
      ]),
    [level, onExplain],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: rows,
    getRowId: (r) => `${r.level}-${r.id}`,
    initialState: { sorting: [{ id: 'band', desc: true }] },
  });
  return (
    <DataTable
      table={table}
      label={`Heat: ${LEVEL_TITLE[level]}`}
      rowTestId={`heat-${level}-row`}
      empty="None yet."
    />
  );
}

function PlazaTable({ rows, onExplain }: { rows: PlazaHeat[]; onExplain: (o: Opened) => void }) {
  const columns = useMemo(
    () =>
      plazaHelper.columns([
        plazaHelper.accessor('name', { header: 'Plaza' }),
        plazaHelper.accessor((r) => bandRank(r.band), {
          id: 'band',
          header: 'Band',
          cell: ({ row }) => <HeatBand band={row.original.band} />,
        }),
        plazaHelper.display({
          id: 'explain',
          header: '',
          cell: ({ row }) => (
            <Button
              size="compact-xs"
              variant="subtle"
              data-testid="heat-explain-plaza"
              onClick={() =>
                onExplain({
                  target: { kind: 'plaza', plazaId: row.original.plaza_id },
                  title: `Heat: ${row.original.name}`,
                })
              }
            >
              Explain
            </Button>
          ),
        }),
      ]),
    [onExplain],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: rows,
    getRowId: (r) => String(r.plaza_id),
    initialState: { sorting: [{ id: 'band', desc: true }] },
  });
  return <DataTable table={table} label="Heat: plazas" rowTestId="heat-plaza-row" />;
}

export function HeatScreen() {
  const { slug = '' } = useParams();
  const heat = useHeat(slug);
  const [opened, setOpened] = useState<Opened | null>(null);
  const onExplain = useMemo(() => (o: Opened) => setOpened(o), []);
  if (heat.isPending) return <Loading />;
  if (!heat.data) return <LoadError title="Heat" error={heat.error} />;
  const h = heat.data;
  return (
    <Stack gap="md" data-testid="heat-screen">
      <Title order={2}>Heat</Title>
      <SimpleGrid cols={{ base: 1, md: 2 }}>
        <Card withBorder data-testid="heat-organisation">
          <Group justify="space-between">
            <Text fw={600}>The organisation</Text>
            <Button
              size="compact-sm"
              variant="light"
              data-testid="heat-explain-organisation"
              onClick={() =>
                setOpened({ target: { kind: 'organisation' }, title: "The organisation's heat" })
              }
            >
              Explain
            </Button>
          </Group>
          <Group gap="sm" mt="xs">
            <HeatBand band={h.organisation.band} testId="heat-org-band" />
            <Text size="sm">This month: {trendLabel(h.organisation.month)}</Text>
            <Text size="sm">Over the year: {trendLabel(h.organisation.year)}</Text>
          </Group>
        </Card>
        <Card withBorder data-testid="heat-press">
          <Group justify="space-between">
            <Text fw={600}>Press attention</Text>
            <Button
              size="compact-sm"
              variant="light"
              data-testid="heat-explain-press"
              onClick={() => setOpened({ target: { kind: 'press' }, title: 'Press attention' })}
            >
              Explain
            </Button>
          </Group>
          <Group gap="sm" mt="xs">
            <HeatBand band={h.press.band} testId="heat-press-band" />
            <Text size="sm">This month: {trendLabel(h.press.month)}</Text>
          </Group>
        </Card>
      </SimpleGrid>
      <Title order={4}>People</Title>
      <RecordTable level="person" rows={h.people} onExplain={onExplain} />
      <Title order={4}>Sites</Title>
      <RecordTable level="site" rows={h.sites} onExplain={onExplain} />
      <Title order={4}>Routes</Title>
      <RecordTable level="route" rows={h.routes} onExplain={onExplain} />
      <Title order={4}>Plazas</Title>
      <PlazaTable rows={h.plazas} onExplain={onExplain} />
      {opened && (
        <HeatExplainDrawer
          slug={slug}
          target={opened.target}
          title={opened.title}
          onClose={() => setOpened(null)}
        />
      )}
    </Stack>
  );
}
