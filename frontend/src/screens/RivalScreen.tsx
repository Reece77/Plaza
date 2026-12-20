// A rival organisation's page (spec 17; PL-M7a): its leader and council with leadership as a
// band, the plazas it holds and claims, its products, its routes through the player's plazas,
// its relation with the player, its last moves and its History by year. From the API only.
import { Anchor, Badge, Button, Card, Group, SimpleGrid, Stack, Text, Title } from '@mantine/core';
import { Link, useParams } from 'react-router';
import { HistoryTable } from '../components/HistoryTable';
import { LoadError, Loading } from '../core/components/ScreenState';
import { useConflictAction, useRival } from '../lib/api';
import { kindLabel, strengthLabel } from '../lib/rivals';

export function RivalScreen() {
  const { slug = '', rivalId = '' } = useParams();
  const page = useRival(slug, Number(rivalId));
  const act = useConflictAction(slug); // PL-M7b
  if (page.isPending) return <Loading />;
  if (!page.data) return <LoadError title="Rival" error={page.error} />;
  const p = page.data;
  const r = p.rival;
  return (
    <Stack gap="md" data-testid="rival-screen">
      <Group gap="sm">
        <Anchor component={Link} to={`/game/${slug}/rivals`} size="sm">
          Rivals
        </Anchor>
        <Text size="sm" c="dimmed">
          /
        </Text>
      </Group>
      <Group gap="sm">
        <Title order={2} data-testid="rival-name">
          {r.name}
        </Title>
        <Badge variant="light" color="gray">
          {kindLabel(r.kind)}
        </Badge>
        <Badge variant="light">{r.personality}</Badge>
        {r.status !== 'active' && (
          <Badge variant="light" color="red">
            Collapsed
          </Badge>
        )}
      </Group>
      <Text size="sm">{p.summary}</Text>
      <SimpleGrid cols={{ base: 1, md: 3 }}>
        <Card withBorder>
          <Text size="xs" c="dimmed">
            Size
          </Text>
          <Text>{r.size_band}</Text>
          <Text size="xs" c="dimmed" mt="xs">
            Strength
          </Text>
          <Text data-testid="rival-strength">{strengthLabel(r.strength.low, r.strength.high)}</Text>
          <Text size="xs" c="dimmed" mt="xs">
            Toward us
          </Text>
          <Text data-testid="rival-relation">{p.relation}</Text>
          {r.status === 'active' && (
            <Button
              size="compact-xs"
              variant="subtle"
              mt={4}
              data-testid="rival-propose-alliance"
              onClick={() => act.mutate({ kind: 'propose_alliance', rival_id: r.id })}
            >
              Propose an alliance
            </Button>
          )}
          {act.data?.messages.map((m, i) => (
            <Text key={i} size="xs">
              {m}
            </Text>
          ))}
          {act.error && (
            <Text c="red" size="xs">
              {act.error.message}
            </Text>
          )}
          <Text size="xs" c="dimmed" mt="xs">
            Founded
          </Text>
          <Text>{p.founded_label}</Text>
        </Card>
        <Card withBorder>
          <Text size="xs" c="dimmed">
            Council
          </Text>
          {p.figures.map((f) => (
            <Text key={f.person_id} size="sm" data-testid="rival-figure">
              {f.name} ({f.role}; {f.leadership})
            </Text>
          ))}
        </Card>
        <Card withBorder>
          <Text size="xs" c="dimmed">
            Territory
          </Text>
          {p.territory.map((t) => (
            <Text key={t.plaza_id} size="sm" data-testid="rival-plaza">
              {t.name}
              {t.claim ? ' (claimed)' : ''}
            </Text>
          ))}
          <Text size="xs" c="dimmed" mt="xs">
            Products
          </Text>
          <Text size="sm">{r.products.join(', ') || '—'}</Text>
          <Text size="xs" c="dimmed" mt="xs">
            Routes through our plazas
          </Text>
          {p.routes_through_player.length === 0 && <Text size="sm">None</Text>}
          {p.routes_through_player.map((x) => (
            <Text key={x.route_id} size="sm">
              {x.name} (through {x.through.join(', ')})
            </Text>
          ))}
        </Card>
        <Card withBorder data-testid="rival-research">
          <Text size="xs" c="dimmed">
            Research (as far as we can tell)
          </Text>
          {p.research.map((b) => (
            <Text key={b.branch} size="sm" data-testid="rival-research-band">
              {b.branch}: {b.band}
            </Text>
          ))}
        </Card>
      </SimpleGrid>
      <Title order={4}>Last moves</Title>
      {r.last_moves.length === 0 && <Text size="sm">None yet.</Text>}
      {r.last_moves.map((m) => (
        <Text key={m.id} size="sm">
          {m.date_label}: {m.line}
        </Text>
      ))}
      <Title order={4}>History</Title>
      <HistoryTable rows={p.history} label="History by year" />
    </Stack>
  );
}
