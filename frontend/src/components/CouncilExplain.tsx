// PL-M6: Explain for the council (spec 17): a holder's confidence (last month's value, the step
// toward the target and any shocks since, with the target's terms), a plaza's tax split into
// the holder's share and tribute, and an open motion's prediction seat by seat. The API builds
// every line; this drawer only formats it.
import { Drawer, Group, Stack, Text } from '@mantine/core';
import { formatMoney } from '../core/lib/format';
import { useCouncilExplain, type CouncilExplain, type CouncilExplainTarget } from '../lib/api';
import { pct } from '../lib/council';

type Unit = CouncilExplain['unit'];

function shown(value: number, unit: Unit): string {
  if (unit === 'cents') return formatMoney(value);
  if (unit === 'bp') return pct(value);
  if (unit === 'points') return value.toFixed(1);
  return String(value);
}

function signed(value: number, unit: Unit, first: boolean): string {
  if (first) return shown(value, unit);
  return `${value < 0 ? '− ' : '+ '}${shown(Math.abs(value), unit)}`;
}

const TOTAL: Readonly<Record<CouncilExplain['kind'], string>> = {
  confidence: 'Confidence now',
  tribute: 'Plaza tax last month',
  motion: 'Chance it passes',
};

export function CouncilExplainBody({ data }: { data: CouncilExplain }) {
  const add = data.how === 'add';
  return (
    <Stack gap={4} data-testid={`council-explain-${data.kind}`}>
      <Text size="sm" c="dimmed">
        {data.subject}
      </Text>
      {data.lines.map((line, i) => (
        <Group key={line.label} justify="space-between" wrap="nowrap" align="flex-start">
          <Text size="sm">{line.label}</Text>
          <Text size="sm" className="tst-num" data-testid="council-explain-line">
            {add ? signed(line.value, line.unit, i === 0) : shown(line.value, line.unit)}
          </Text>
        </Group>
      ))}
      <Group justify="space-between" style={{ borderTop: '1px solid var(--tst-rule)' }} pt={4}>
        <Text size="sm" fw={600}>
          {TOTAL[data.kind]}
        </Text>
        <Text size="sm" fw={600} className="tst-num" data-testid="council-explain-total">
          {shown(data.total, data.unit)}
        </Text>
      </Group>
      {data.notes.length > 0 && (
        <Stack gap={2} mt="sm" data-testid="council-explain-notes">
          {data.kind === 'confidence' && (
            <Text size="xs" fw={600} c="dimmed">
              The target it moves toward
            </Text>
          )}
          {data.notes.map((n) => (
            <Group key={n.label} justify="space-between" wrap="nowrap" align="flex-start">
              <Text size="xs" c="dimmed">
                {n.label}
              </Text>
              <Text size="xs" c="dimmed" className="tst-num">
                {shown(n.value, n.unit)}
              </Text>
            </Group>
          ))}
        </Stack>
      )}
    </Stack>
  );
}

export function CouncilExplainDrawer({
  slug,
  target,
  title,
  onClose,
}: {
  slug: string;
  target: CouncilExplainTarget;
  title: string;
  onClose: () => void;
}) {
  const explain = useCouncilExplain(slug, target);
  return (
    <Drawer opened onClose={onClose} position="right" title={title} size="lg">
      {explain.isPending && <Text size="sm">Loading…</Text>}
      {explain.data && <CouncilExplainBody data={explain.data} />}
      {explain.error && <Text c="red">{explain.error.message}</Text>}
    </Drawer>
  );
}
