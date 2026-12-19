// PL-M17: the monthly digest at the top of the Inbox: what each area's owner did last month,
// the proposals they made and what is worth the player's attention. From the API (getDigest).
import { Anchor, Badge, Card, Group, List, Stack, Text, Title } from '@mantine/core';
import { Link } from 'react-router';
import { formatMoney } from '../core/lib/format';
import { useDigest } from '../lib/api';
import { kpiTrend, kpiValue } from '../lib/automation';

export function DigestCard({ slug, enabled }: { slug: string; enabled: boolean }) {
  const digest = useDigest(slug, enabled);
  if (!enabled || !digest.data) return null;
  const d = digest.data;
  return (
    <Card withBorder data-testid="digest">
      <Stack gap="xs">
        <Group justify="space-between">
          <Title order={3}>{d.title}</Title>
          <Anchor component={Link} to={`/game/${slug}/automation`} size="sm">
            Automation
          </Anchor>
        </Group>
        {d.opening && (
          <Text size="sm" style={{ whiteSpace: 'pre-wrap' }} data-testid="digest-opening">
            {d.opening}
          </Text>
        )}
        {d.areas.map((a) => (
          <Stack key={a.key} gap={2} data-testid={`digest-area-${a.key}`}>
            <Group gap="xs">
              <Text fw={600} size="sm">
                {a.label}
              </Text>
              <Text size="xs" c="dimmed">
                {a.owner_name} · {a.decisions} decision{a.decisions === 1 ? '' : 's'} ·{' '}
                {formatMoney(a.committed_cents)} committed
              </Text>
              {a.no_time && (
                <Badge size="xs" color="orange" variant="light">
                  no time for everything
                </Badge>
              )}
              {a.over_budget && (
                <Badge size="xs" color="orange" variant="light">
                  held at the monthly cap
                </Badge>
              )}
            </Group>
            {a.lines.length > 0 && (
              <List size="sm" spacing={0}>
                {a.lines.map((line, i) => (
                  <List.Item key={i}>{line}</List.Item>
                ))}
                {a.more_lines > 0 && <List.Item>and {a.more_lines} more</List.Item>}
              </List>
            )}
            {a.kpis.length > 0 && (
              <Text size="xs" c="dimmed">
                {a.kpis.map((k) => `${k.label} ${kpiValue(k)} ${kpiTrend(k)}`.trim()).join(' · ')}
              </Text>
            )}
          </Stack>
        ))}
        {d.worth.length > 0 && (
          <>
            <Text fw={600} size="sm">
              Worth your attention
            </Text>
            <List size="sm" spacing={0} data-testid="digest-worth">
              {d.worth.map((w, i) => (
                <List.Item key={i}>{w}</List.Item>
              ))}
            </List>
          </>
        )}
      </Stack>
    </Card>
  );
}
