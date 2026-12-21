// PL-M18: the Leader screen (spec 17; ADR PL-0021). Stress with its causes, a burnout's answer,
// energy, the persona's traits with their causes, lifestyle and protection, the leader's
// account, a warning, the generations and the campaign's length. Every figure and word comes
// from the API; a chance of death never reaches it.
import {
  Alert,
  Badge,
  Button,
  Card,
  Group,
  List,
  Progress,
  Select,
  SimpleGrid,
  Stack,
  Table,
  Text,
  Title,
} from '@mantine/core';
import { Link, useParams } from 'react-router';
import { StrainMeter } from '../components/StrainMeter';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoney } from '../core/lib/format';
import { useLeader, useLeaderAction, type LeaderData } from '../lib/api';

// The API's own keys for the two pickers (the request bodies' literal types).
const asLifestyle = (k: string): 'modest' | 'comfortable' | 'lavish' =>
  k === 'modest' || k === 'lavish' ? k : 'comfortable';
const asProtection = (k: string): 'none' | 'some' | 'full' =>
  k === 'some' || k === 'full' ? k : 'none';

function CampaignEnd({ slug, leader }: { slug: string; leader: LeaderData }) {
  const act = useLeaderAction(slug);
  return (
    <Alert color="yellow" title="The campaign has reached its end" data-testid="campaign-end">
      <Stack gap="xs">
        <Text size="sm">
          {leader.last_month} has been played. End the campaign here, or continue as a dynasty to
          December 2065.
        </Text>
        <Group gap="sm">
          <Button
            onClick={() => act.mutate({ kind: 'continue_dynasty' })}
            loading={act.isPending}
            disabled={!leader.can_choose_dynasty}
            data-testid="continue-dynasty"
          >
            Continue as a dynasty
          </Button>
          <Button
            variant="default"
            onClick={() => act.mutate({ kind: 'end_campaign' })}
            loading={act.isPending}
            data-testid="end-campaign"
          >
            End the campaign
          </Button>
        </Group>
        {act.error && <Text c="red">{act.error.message}</Text>}
      </Stack>
    </Alert>
  );
}

export function LeaderScreen() {
  const { slug = '' } = useParams();
  const leader = useLeader(slug);
  const act = useLeaderAction(slug);
  if (leader.isPending) return <Loading />;
  if (!leader.data) return <LoadError title="Leader" error={leader.error} />;
  const l = leader.data;
  const used = l.energy_budget - l.energy_left;
  return (
    <Stack gap="md" data-testid="leader-screen">
      <Group justify="space-between">
        <Title order={2}>
          {l.name}, {l.age}
        </Title>
        <Group gap="xs">
          {l.known_as && <Badge data-testid="known-as">Known as {l.known_as}</Badge>}
          <Badge variant="outline" data-testid="campaign-length">
            {l.length === 'dynasty' ? 'Dynasty' : 'Standard'} to {l.last_month}
          </Badge>
        </Group>
      </Group>
      {l.at_end && <CampaignEnd slug={slug} leader={l} />}
      {l.warned && (
        <Alert color="red" title="The leader is warned" data-testid="leader-warning">
          <Stack gap="xs">
            <Text size="sm">
              The leader&apos;s own heat is extreme while the organisation is at war (
              {l.warning_months} month{l.warning_months === 1 ? '' : 's'}). Raise protection or go
              to ground.
            </Text>
            <Group gap="sm">
              <Button
                size="xs"
                onClick={() => act.mutate({ kind: 'go_to_ground' })}
                disabled={l.ground_until !== null}
                data-testid="go-to-ground"
              >
                Go to ground
              </Button>
              {l.ground_until && <Text size="sm">Gone to ground until {l.ground_until}.</Text>}
            </Group>
          </Stack>
        </Alert>
      )}
      {l.burnout_open && (
        <Alert color="orange" title="The leader burned out" data-testid="burnout">
          <Group gap="sm">
            <Button size="xs" onClick={() => act.mutate({ kind: 'rest' })} data-testid="rest">
              Rest a month
            </Button>
            <Button
              size="xs"
              variant="default"
              component={Link}
              to={`/game/${slug}/automation`}
              data-testid="hand-to-owners"
            >
              Hand more to the owners
            </Button>
            <Button
              size="xs"
              variant="default"
              onClick={() => act.mutate({ kind: 'push_on' })}
              data-testid="push-on"
            >
              Push on
            </Button>
          </Group>
        </Alert>
      )}
      {act.error && (
        <Text c="red" role="alert">
          {act.error.message}
        </Text>
      )}
      <SimpleGrid cols={{ base: 1, md: 2 }}>
        <Card withBorder padding="sm" data-testid="leader-stress">
          <Title order={4} mb="xs">
            Stress
          </Title>
          <StrainMeter strain={l.stress} burntOut={l.burnt_out} />
          <Text size="xs" c="dimmed" mt={4}>
            {l.stress_before} at the start of last month&apos;s leader phase.
          </Text>
          {l.stress_parts.length === 0 ? (
            <Text size="sm" c="dimmed">
              Nothing added or relieved stress last month.
            </Text>
          ) : (
            <Table data-testid="stress-parts">
              <Table.Tbody>
                {l.stress_parts.map((p) => (
                  <Table.Tr key={p.key}>
                    <Table.Td>{p.label}</Table.Td>
                    <Table.Td className="tst-num">
                      {p.points > 0 ? '+' : ''}
                      {p.points.toFixed(1)}
                    </Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          )}
        </Card>
        <Card withBorder padding="sm" data-testid="leader-energy">
          <Title order={4} mb="xs">
            Energy
          </Title>
          <Progress
            value={l.energy_budget ? (100 * used) / l.energy_budget : 0}
            aria-label="Energy used"
          />
          <Text size="sm" mt={4}>
            {l.energy_left} of {l.energy_budget} left this month; {l.family_time} given to the
            family.
          </Text>
        </Card>
        <Card withBorder padding="sm" data-testid="leader-persona">
          <Title order={4} mb="xs">
            Persona
          </Title>
          <Stack gap={6}>
            {l.traits.map((t) => (
              <div key={t.key} data-testid={`trait-${t.key}`}>
                <Group justify="space-between">
                  <Text size="sm" title={t.explain}>
                    {t.label}
                    {l.lean === t.key ? ' (lean)' : ''}
                  </Text>
                  <Text size="sm" className="tst-num">
                    {t.value}
                  </Text>
                </Group>
                <Progress value={t.value} size="xs" aria-label={t.label} />
                {t.causes.length > 0 && (
                  <Text size="xs" c="dimmed">
                    {t.causes
                      .slice(-3)
                      .map((c) => `${c.month}: ${c.source} +${c.points.toFixed(1)}`)
                      .join('; ')}
                  </Text>
                )}
              </div>
            ))}
          </Stack>
        </Card>
        <Card withBorder padding="sm" data-testid="leader-money">
          <Title order={4} mb="xs">
            Living and the account
          </Title>
          <Text size="sm" data-testid="leader-account">
            The leader&apos;s account: {formatMoney(l.account_cents)}
          </Text>
          <Select
            label="Lifestyle"
            data={l.lifestyles.map((x) => ({
              value: x.key,
              label: `${x.label} (${formatMoney(x.cost_cents)} a month)`,
            }))}
            value={l.lifestyle}
            onChange={(v) => {
              const x = l.lifestyles.find((y) => y.key === v);
              if (x) act.mutate({ kind: 'set_lifestyle', level: asLifestyle(x.key) });
            }}
            allowDeselect={false}
            data-testid="lifestyle"
          />
          <Select
            label="Protection"
            data={l.protections.map((x) => ({
              value: x.key,
              label: `${x.label} (${formatMoney(x.cost_cents)} a month)`,
            }))}
            value={l.protection}
            onChange={(v) => {
              const x = l.protections.find((y) => y.key === v);
              if (x) act.mutate({ kind: 'set_protection', level: asProtection(x.key) });
            }}
            allowDeselect={false}
            data-testid="protection"
          />
          {l.length === 'standard' && !l.at_end && (
            <Button
              mt="sm"
              size="xs"
              variant="default"
              onClick={() => act.mutate({ kind: 'continue_dynasty' })}
              disabled={!l.can_choose_dynasty}
              data-testid="choose-dynasty"
            >
              Play on as a dynasty to 2065
            </Button>
          )}
        </Card>
      </SimpleGrid>
      <Card withBorder padding="sm" data-testid="generations">
        <Title order={4} mb="xs">
          Generations
        </Title>
        <List size="sm">
          {l.generations.map((g) => (
            <List.Item key={`${g.person_id}-${g.from_label}`}>
              {g.name}
              {g.heir ? ' (heir)' : ''}: {g.from_label} to {g.to_label || 'now'}
              {g.how ? `, ${g.how}` : ''}
            </List.Item>
          ))}
        </List>
      </Card>
    </Stack>
  );
}
