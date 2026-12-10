// PL-M7d: Explain for a product's reputation and a market's harm (spec 17). The API builds
// every line from shown values (bands, tiers, whole-point percentages, 5% shares); this
// drawer only formats them. No exact reputation or harm value reaches the page.
import { Drawer, Group, Stack, Text } from '@mantine/core';
import {
  useHarmExplain,
  useReputationExplain,
  type HarmExplain,
  type ReputationExplain,
} from '../lib/api';

type Line = ReputationExplain['lines'][number];
type Share = HarmExplain['sources'][number];

function shown(line: Line): string {
  if (line.unit === 'band' || line.unit === 'tier') return line.text;
  if (line.unit === 'pct') return `${line.value > 0 ? '+' : ''}${line.value}%`;
  if (line.unit === 'points') return `+${line.value} points`;
  if (line.unit === 'lots') return line.value ? `${line.value} lots` : '';
  return String(line.value);
}

function Lines({ lines, testId }: { lines: Line[]; testId: string }) {
  return (
    <Stack gap={4} data-testid={testId}>
      {lines.map((line) => (
        <Group key={line.label} justify="space-between" wrap="nowrap">
          <Text size="sm">{line.label}</Text>
          <Text size="sm" className="tst-num">
            {shown(line)}
          </Text>
        </Group>
      ))}
    </Stack>
  );
}

function Shares({ title, shares }: { title: string; shares: Share[] }) {
  return (
    <Stack gap={2}>
      <Text size="sm" fw={600}>
        {title}
      </Text>
      {shares.length === 0 && (
        <Text size="sm" c="dimmed">
          None
        </Text>
      )}
      {shares.map((s) => (
        <Group key={s.key} justify="space-between" wrap="nowrap">
          <Text size="sm">{s.label}</Text>
          <Text size="sm" className="tst-num">
            {s.pct}%
          </Text>
        </Group>
      ))}
    </Stack>
  );
}

export function ReputationExplainDrawer({
  slug,
  market,
  product,
  onClose,
}: {
  slug: string;
  market: string;
  product: string;
  onClose: () => void;
}) {
  const explain = useReputationExplain(slug, market, product);
  return (
    <Drawer
      opened
      onClose={onClose}
      position="right"
      title={explain.data ? `${explain.data.subject}: reputation` : 'Reputation'}
    >
      {explain.isPending && <Text size="sm">Loading…</Text>}
      {explain.data && (
        <Stack gap="sm">
          <Text size="sm" data-testid="reputation-explain-band">
            Reputation {explain.data.band} · {explain.data.month} this month · {explain.data.year}{' '}
            over the year
          </Text>
          <Lines lines={explain.data.lines} testId="reputation-explain" />
        </Stack>
      )}
      {explain.error && <Text c="red">{explain.error.message}</Text>}
    </Drawer>
  );
}

export function HarmExplainDrawer({
  slug,
  market,
  onClose,
}: {
  slug: string;
  market: string;
  onClose: () => void;
}) {
  const explain = useHarmExplain(slug, market);
  return (
    <Drawer
      opened
      onClose={onClose}
      position="right"
      title={explain.data ? explain.data.subject : 'Harm'}
    >
      {explain.isPending && <Text size="sm">Loading…</Text>}
      {explain.data && (
        <Stack gap="sm" data-testid="harm-explain">
          <Text size="sm" data-testid="harm-explain-band">
            Harm {explain.data.band} · {explain.data.month} this month · {explain.data.year} over
            the year
          </Text>
          <Shares title="Where the index comes from" shares={explain.data.sources} />
          <Shares title="This month's rise" shares={explain.data.month_sources} />
          <Text size="sm" fw={600}>
            Outcomes
          </Text>
          <Lines lines={explain.data.outcomes} testId="harm-explain-outcomes" />
        </Stack>
      )}
      {explain.error && <Text c="red">{explain.error.message}</Text>}
    </Drawer>
  );
}
