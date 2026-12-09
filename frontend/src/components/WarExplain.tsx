// PL-M7b: Explain on a war's strength and monthly shift (spec 17; ADR PL-0010). The player's
// side is exact, term by term; a rival's strength is an estimate (a low and a high). Every
// number comes from the API; this only lays the lines out.
import { Drawer, Group, Stack, Text } from '@mantine/core';
import { formatMoney } from '../core/lib/format';
import { useWarExplain, type WarExplainKind } from '../lib/api';
import { explainValue, hundredths } from '../lib/conflict';

type Line = { label: string; value: number; unit: string };

function Lines({ lines, testId }: { lines: Line[]; testId: string }) {
  return (
    <Stack gap={4}>
      {lines.map((l, i) => (
        <Group key={i} justify="space-between" wrap="nowrap" data-testid={testId}>
          <Text size="sm">{l.label}</Text>
          <Text size="sm" ff="monospace">
            {explainValue(l.value, l.unit, formatMoney)}
          </Text>
        </Group>
      ))}
    </Stack>
  );
}

export function WarExplainDrawer({
  slug,
  warId,
  target,
  title,
  onClose,
}: {
  slug: string;
  warId: number;
  target: { kind: WarExplainKind; plazaId: number; orgId?: number };
  title: string;
  onClose: () => void;
}) {
  const explain = useWarExplain(slug, warId, target);
  const d = explain.data;
  return (
    <Drawer opened onClose={onClose} position="right" title={title} size="md">
      {explain.isPending && <Text size="sm">Loading…</Text>}
      {d && (
        <Stack gap="sm" data-testid="war-explain">
          {d.kind === 'strength' && d.exact && (
            <>
              <Text size="xs" c="dimmed">
                Each member working the plaza by role, security (the range known of them, its
                middle) and morale; then spending and allies. The sum times the multiplier is the
                strength.
              </Text>
              <Lines lines={d.lines} testId="war-explain-line" />
              <Group justify="space-between">
                <Text size="sm" fw={600}>
                  Before the multiplier
                </Text>
                <Text size="sm" ff="monospace" data-testid="war-explain-base">
                  {hundredths(d.base)}
                </Text>
              </Group>
              <Lines lines={d.notes} testId="war-explain-note" />
              <Group justify="space-between">
                <Text size="sm" fw={600}>
                  Strength
                </Text>
                <Text size="sm" ff="monospace" data-testid="war-explain-total">
                  {hundredths(d.total)}
                </Text>
              </Group>
            </>
          )}
          {d.kind === 'strength' && !d.exact && (
            <>
              <Text size="xs" c="dimmed">
                What is known of {d.org}: an estimate from its size, the plazas it holds and its
                allies. It narrows as more is learned of it.
              </Text>
              <Lines lines={d.lines} testId="war-explain-line" />
              <Text size="sm" data-testid="war-explain-range">
                Strength between {hundredths(d.low ?? 0)} and {hundredths(d.high ?? 0)}
              </Text>
            </>
          )}
          {d.kind === 'shift' && (
            <>
              <Text size="xs" c="dimmed">
                Last month&apos;s change in control, toward the attacker when positive.
              </Text>
              <Lines lines={d.lines} testId="war-explain-line" />
              <Group justify="space-between">
                <Text size="sm" fw={600}>
                  The shift
                </Text>
                <Text size="sm" ff="monospace" data-testid="war-explain-total">
                  {explainValue(d.total, 'bp', formatMoney)}
                </Text>
              </Group>
              <Lines lines={d.notes} testId="war-explain-note" />
            </>
          )}
        </Stack>
      )}
      {explain.error && <Text c="red">{explain.error.message}</Text>}
    </Drawer>
  );
}
