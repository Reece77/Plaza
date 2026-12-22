// PL-M9d: "What brought us down" (spec 20): after game over, the end, the chain of events that
// led to it, the peaks, the members lost and the last curves. From the event log through the
// API; nothing computed here.
import { Card, List, Stack, Text, Title } from '@mantine/core';
import { useParams } from 'react-router';
import { ScoreCard } from '../components/ScoreCard';
import { StatChart } from '../components/StatChart';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoneyShort } from '../core/lib/format';
import { useScore } from '../lib/api';
import { useDownfall } from '../lib/presentation';

export function DownfallScreen() {
  const { slug = '' } = useParams();
  const down = useDownfall(slug);
  const score = useScore(slug, down.data !== undefined); // PL-M19
  if (down.isPending) return <Loading />;
  if (!down.data) {
    return (
      <Stack gap="md" data-testid="downfall-screen">
        <Title order={2}>What brought us down</Title>
        {down.error && 'code' in down.error && down.error.code === 'not_game_over' ? (
          <Text c="dimmed">The organisation still stands. This page opens when the game ends.</Text>
        ) : (
          <LoadError title="What brought us down" error={down.error} />
        )}
      </Stack>
    );
  }
  const d = down.data;
  const rows = d.curves.map((c) => ({
    label: c.date_label,
    members: c.members,
    plazas: c.plazas,
    dirty: c.dirty_cash_cents,
    clean: c.clean_cash_cents,
  }));
  return (
    <Stack gap="md" data-testid="downfall-screen">
      <Title order={2}>{d.title}</Title>
      <Text data-testid="downfall-end">{d.end_line}</Text>
      <Card withBorder padding="sm">
        <Title order={4} mb="xs">
          {d.chain_heading}
        </Title>
        {d.chain.length === 0 ? (
          <Text c="dimmed" size="sm">
            Nothing was logged in those years.
          </Text>
        ) : (
          <Stack gap={4}>
            {d.chain.map((e, i) => (
              <Text key={`${e.turn}-${i}`} size="sm" fw={e.major ? 600 : 400}>
                {e.date_label}: {e.headline}
              </Text>
            ))}
          </Stack>
        )}
      </Card>
      <Card withBorder padding="sm">
        <Title order={4} mb="xs">
          {d.peak_heading}
        </Title>
        <List size="sm">
          {d.peaks.map((p) => (
            <List.Item key={p.what}>{p.line}</List.Item>
          ))}
        </List>
      </Card>
      <Card withBorder padding="sm">
        <Title order={4} mb="xs">
          {d.losses_heading}
        </Title>
        {d.losses.length === 0 ? (
          <Text c="dimmed" size="sm">
            No member was lost.
          </Text>
        ) : (
          <List size="sm">
            {d.losses.map((l) => (
              <List.Item key={l.reason}>{l.line}</List.Item>
            ))}
          </List>
        )}
      </Card>
      {score.data && <ScoreCard score={score.data} />}
      <Title order={4}>{d.curves_heading}</Title>
      <StatChart
        title="Members"
        rows={rows}
        series={[{ key: 'members', label: 'Members', slot: 0 }]}
        testId="downfall-members"
      />
      <StatChart
        title="Plazas held"
        rows={rows}
        series={[{ key: 'plazas', label: 'Plazas held', slot: 1 }]}
        testId="downfall-plazas"
      />
      <StatChart
        title="Cash in both books"
        rows={rows}
        series={[
          { key: 'dirty', label: 'Dirty cash', slot: 1 },
          { key: 'clean', label: 'Clean cash', slot: 2 },
        ]}
        format={(v) => formatMoneyShort(Math.round(v))}
        testId="downfall-cash"
      />
    </Stack>
  );
}
