// PL-M9d: Statistics. History graphs over time (members, plazas, both books' cash, revenue by
// product, the heat and press bands, rivals' strength ranges and plazas) and a December
// comparison with each rival, on shown values only (bands and ranges). Every chart has a table
// view. From the API; nothing computed here but chart rows.
import { Group, SegmentedControl, Stack, Table, Tabs, Text, Title } from '@mantine/core';
import { useState } from 'react';
import { useParams } from 'react-router';
import { StatChart, type Series } from '../components/StatChart';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoneyShort } from '../core/lib/format';
import {
  lastMonths,
  monthRows,
  STAT_RANGES,
  rivalRows,
  soldProducts,
  useStatistics,
  type Statistics,
} from '../lib/presentation';

const money = (v: number) => formatMoneyShort(Math.round(v));

function Comparison({ s }: { s: Statistics }) {
  return (
    <Stack gap="md" data-testid="stats-comparison">
      <Text size="xs" c="dimmed">
        Each December: the organisation beside every rival, as the Rivals screen showed them.
      </Text>
      {[...s.comparison].reverse().map((y) => (
        <Stack key={y.year} gap={4}>
          <Text fw={600}>
            {y.date_label}: you held {y.plazas} plaza{y.plazas === 1 ? '' : 's'} (size {y.size_band}
            )
          </Text>
          <Table striped withTableBorder fz="xs">
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Rival</Table.Th>
                <Table.Th>Size</Table.Th>
                <Table.Th>Strength</Table.Th>
                <Table.Th>Plazas</Table.Th>
                <Table.Th>Wars with you</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {y.rivals.map((r) => (
                <Table.Tr key={r.rival_id}>
                  <Table.Td>{r.name}</Table.Td>
                  <Table.Td>{r.size_band}</Table.Td>
                  <Table.Td>
                    {r.strength_low === null
                      ? 'not recorded'
                      : r.strength_low === r.strength_high
                        ? r.strength_low
                        : `${r.strength_low} to ${r.strength_high}`}
                  </Table.Td>
                  <Table.Td>{r.plazas}</Table.Td>
                  <Table.Td>{r.wars_with_us}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Stack>
      ))}
    </Stack>
  );
}

function Rivals({ s }: { s: Statistics }) {
  const rows = rivalRows(s);
  const plazas: Series[] = s.rivals.map((r, i) => ({
    key: `plazas.${r.rival_id}`,
    label: r.name,
    slot: i,
  }));
  return (
    <Stack gap="lg" data-testid="stats-rivals">
      <StatChart
        title="Rivals' plazas held"
        rows={rows}
        series={plazas}
        testId="chart-rival-plazas"
      />
      {/* Colour follows the rival (its slot in the plazas chart); the upper band is dashed. */}
      {s.rivals.map((r, i) => (
        <StatChart
          key={r.rival_id}
          title={`${r.name}: shown strength range`}
          rows={rows}
          series={[
            { key: `low.${r.rival_id}`, label: 'Lower band', slot: i },
            { key: `high.${r.rival_id}`, label: 'Upper band', slot: i, dashed: true },
          ]}
          kind="step"
          ticks={s.strength_bands}
          testId={`chart-rival-${r.rival_id}`}
        />
      ))}
    </Stack>
  );
}

export function StatisticsScreen() {
  const { slug = '' } = useParams();
  const stats = useStatistics(slug);
  const [range, setRange] = useState<string>('all');
  if (stats.isPending) return <Loading />;
  if (!stats.data) return <LoadError title="Statistics" error={stats.error} />;
  const months = STAT_RANGES.find((r) => r.value === range)?.months ?? null;
  const s = lastMonths(stats.data, months);
  const rows = monthRows(s.months);
  const handover = s.months.find((m) => !m.before_handover);
  const products = soldProducts(s).map((p) => ({
    key: `revenue.${p.key}`,
    label: p.name,
    slot: s.products.findIndex((x) => x.key === p.key),
  }));
  return (
    <Stack gap="md" data-testid="statistics-screen">
      <Group justify="space-between">
        <Title order={2}>Statistics</Title>
        <SegmentedControl
          size="xs"
          value={range}
          onChange={setRange}
          data={STAT_RANGES.map((r) => ({ value: r.value, label: r.label }))}
          aria-label="Months shown"
          data-testid="stats-range"
        />
      </Group>
      {s.handover_turn > 0 && handover && (
        <Text size="xs" c="dimmed">
          The months before {handover.date_label} were played before you took charge.
        </Text>
      )}
      {s.months.length === 0 ? (
        <Text c="dimmed">No month has been played yet.</Text>
      ) : (
        <Tabs defaultValue="organisation" keepMounted={false}>
          <Tabs.List>
            <Tabs.Tab value="organisation">Organisation</Tabs.Tab>
            <Tabs.Tab value="money">Money</Tabs.Tab>
            <Tabs.Tab value="revenue">Revenue</Tabs.Tab>
            <Tabs.Tab value="heat">Heat</Tabs.Tab>
            <Tabs.Tab value="rivals">Rivals</Tabs.Tab>
            <Tabs.Tab value="comparison">Comparison</Tabs.Tab>
          </Tabs.List>
          <Tabs.Panel value="organisation" pt="md">
            <Stack gap="lg">
              <StatChart
                title="Members"
                rows={rows}
                series={[{ key: 'members', label: 'Members', slot: 0 }]}
                testId="chart-members"
              />
              <StatChart
                title="Plazas"
                rows={rows}
                series={[
                  { key: 'plazas_held', label: 'Held', slot: 0 },
                  { key: 'plazas_contested', label: 'Contested', slot: 1 },
                ]}
                testId="chart-plazas"
              />
            </Stack>
          </Tabs.Panel>
          <Tabs.Panel value="money" pt="md">
            <Stack gap="lg">
              <StatChart
                title="Cash in both books"
                rows={rows}
                series={[
                  { key: 'dirty_cash', label: 'Dirty cash', slot: 1 },
                  { key: 'clean_cash', label: 'Clean cash', slot: 2 },
                ]}
                format={money}
                testId="chart-cash"
              />
              <StatChart
                title="Plaza tax"
                rows={rows}
                series={[{ key: 'plaza_tax', label: 'Plaza tax', slot: 3 }]}
                format={money}
                testId="chart-tax"
              />
            </Stack>
          </Tabs.Panel>
          <Tabs.Panel value="revenue" pt="md">
            {products.length === 0 ? (
              <Text c="dimmed">Nothing has sold yet.</Text>
            ) : (
              <StatChart
                title="Revenue by product"
                rows={rows}
                series={products}
                kind="stacked"
                format={money}
                testId="chart-revenue"
              />
            )}
          </Tabs.Panel>
          <Tabs.Panel value="heat" pt="md">
            <StatChart
              title="The organisation's heat and press bands"
              rows={rows}
              series={[
                { key: 'heat_band', label: 'Heat', slot: 7 },
                { key: 'press_band', label: 'Press', slot: 6, dashed: true },
              ]}
              kind="step"
              ticks={s.heat_bands}
              testId="chart-heat"
            />
          </Tabs.Panel>
          <Tabs.Panel value="rivals" pt="md">
            <Rivals s={s} />
          </Tabs.Panel>
          <Tabs.Panel value="comparison" pt="md">
            <Comparison s={s} />
          </Tabs.Panel>
        </Tabs>
      )}
    </Stack>
  );
}
