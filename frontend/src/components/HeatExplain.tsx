// PL-M5a: Explain for heat (spec 17; ADR PL-0005, Reece's question 2): a band, its trend over
// the month and the year, and each source's share of the present heat in 5% steps, largest
// first. No exact value is sent or shown.
import { Badge, Drawer, Group, Stack, Text } from '@mantine/core';
import { useHeatExplain, type HeatExplainData, type HeatExplainTarget } from '../lib/api';
import { bandColour, bandLabel, trendLabel } from '../lib/heat';

export function HeatBand({ band, testId }: { band: string | null | undefined; testId?: string }) {
  return (
    <Badge color={bandColour(band)} variant="light" data-testid={testId ?? 'heat-band'}>
      {bandLabel(band)}
    </Badge>
  );
}

export function HeatExplainBody({ data }: { data: HeatExplainData }) {
  return (
    <Stack gap={6} data-testid="heat-explain">
      <Group gap="sm">
        <HeatBand band={data.band} testId="heat-explain-band" />
        {data.month && <Text size="sm">This month: {trendLabel(data.month)}</Text>}
        {data.year && <Text size="sm">Over the year: {trendLabel(data.year)}</Text>}
      </Group>
      <Text size="xs" c="dimmed">
        Each source&apos;s share of the heat now, in 5% steps.
      </Text>
      {data.shares.length === 0 && <Text size="sm">No heat yet.</Text>}
      {data.shares.map((s) => (
        <Group key={s.key} justify="space-between" wrap="nowrap" data-testid="heat-explain-share">
          <Text size="sm">{s.label}</Text>
          <Text size="sm" className="tst-num">
            {s.pct}%
          </Text>
        </Group>
      ))}
      {data.hottest.length > 0 && (
        <Stack gap={2} mt="sm" data-testid="heat-explain-hottest">
          <Text size="xs" fw={600} c="dimmed">
            Hottest
          </Text>
          {data.hottest.map((h) => (
            <Group key={`${h.level}-${h.id}`} justify="space-between" wrap="nowrap">
              <Text size="xs">
                {h.level === 'person' ? 'Member' : h.level === 'site' ? 'Site' : 'Route'}: {h.name}
              </Text>
              <HeatBand band={h.band} testId="heat-hottest-band" />
            </Group>
          ))}
        </Stack>
      )}
    </Stack>
  );
}

export function HeatExplainDrawer({
  slug,
  target,
  title,
  onClose,
}: {
  slug: string;
  target: HeatExplainTarget;
  title: string;
  onClose: () => void;
}) {
  const explain = useHeatExplain(slug, target);
  return (
    <Drawer opened onClose={onClose} position="right" title={title} size="md">
      {explain.isPending && <Text size="sm">Loading…</Text>}
      {explain.data && <HeatExplainBody data={explain.data} />}
      {explain.error && <Text c="red">{explain.error.message}</Text>}
    </Drawer>
  );
}
