// PL-M7b: the war panel (spec 17; ADR PL-0010). Both sides, the contested plazas with last
// month's shift, the player's intensity and spending controls, the cost and months of cash,
// a truce, and Explain on each side's strength and on the shift. From the API only.
import {
  Anchor,
  Badge,
  Button,
  Card,
  Group,
  NumberInput,
  SegmentedControl,
  SimpleGrid,
  Stack,
  Table,
  Text,
  Title,
} from '@mantine/core';
import { useState } from 'react';
import { Link, useParams } from 'react-router';
import { WarExplainDrawer } from '../components/WarExplain';
import { formatMoney } from '../core/lib/format';
import { LoadError, Loading } from '../core/components/ScreenState';
import { useConflictAction, useWar, type WarExplainKind, type WarSide } from '../lib/api';
import { INTENSITIES, intensityLabel, shiftLabel, warStatus } from '../lib/conflict';

function SideCard({ side, ours }: { side: WarSide; ours: boolean }) {
  return (
    <Card withBorder data-testid={ours ? 'war-our-side' : 'war-their-side'}>
      <Text size="xs" c="dimmed">
        {side.role === 'attacker' ? 'Attacker' : 'Defender'}
      </Text>
      <Text fw={600}>{side.name}</Text>
      <Text size="sm">At {intensityLabel(side.intensity)}</Text>
      <Text size="sm">Members lost: {side.members_lost}</Text>
      {ours && (
        <>
          <Text size="sm">Spent so far: {formatMoney(side.cost_cents ?? 0)}</Text>
          <Text size="sm">Heat added: {Math.round((side.heat_bp ?? 0) / 100)} points</Text>
          <Text size="sm">Press added: {Math.round((side.press_bp ?? 0) / 100)} points</Text>
        </>
      )}
    </Card>
  );
}

export function WarScreen() {
  const { slug = '', warId = '' } = useParams();
  const id = Number(warId);
  const war = useWar(slug, id);
  const act = useConflictAction(slug);
  const [explain, setExplain] = useState<{
    kind: WarExplainKind;
    plazaId: number;
    orgId?: number;
    title: string;
  } | null>(null);
  const [spending, setSpending] = useState<number | null>(null);
  if (war.isPending) return <Loading />;
  if (!war.data) return <LoadError title="War" error={war.error} />;
  const w = war.data;
  const ours =
    w.player_role === 'none' ? null : w.player_role === 'attacker' ? w.attacker : w.defender;
  const theirs = ours === null ? null : ours === w.attacker ? w.defender : w.attacker;
  const active = w.status === 'active';
  const messages = act.data?.messages ?? [];
  return (
    <Stack gap="md" data-testid="war-screen">
      <Group gap="sm">
        <Anchor component={Link} to={`/game/${slug}/rivals`} size="sm">
          Rivals
        </Anchor>
        <Text size="sm" c="dimmed">
          / War
        </Text>
      </Group>
      <Group gap="sm">
        <Title order={2} data-testid="war-title">
          {w.attacker.name} against {w.defender.name}
        </Title>
        <Badge variant="light" color={active ? 'red' : 'gray'} data-testid="war-status">
          {warStatus(w.status, w.end_reason)}
        </Badge>
      </Group>
      <Text size="sm" c="dimmed">
        Since {w.opened_label}
        {w.ended_label ? `, ended ${w.ended_label}` : ''}; {w.months} month(s) fought.
      </Text>
      <SimpleGrid cols={{ base: 1, md: 2 }}>
        <SideCard side={w.attacker} ours={ours === w.attacker} />
        <SideCard side={w.defender} ours={ours === w.defender} />
      </SimpleGrid>
      <Title order={4}>Contested plazas</Title>
      <Table striped withTableBorder aria-label="Contested plazas">
        <Table.Thead>
          <Table.Tr>
            <Table.Th>Plaza</Table.Th>
            <Table.Th>Holder</Table.Th>
            <Table.Th>Control</Table.Th>
            <Table.Th>Last month</Table.Th>
            <Table.Th>Explain</Table.Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {w.fronts.map((f) => (
            <Table.Tr key={f.plaza_id} data-testid="war-front">
              <Table.Td>{f.plaza}</Table.Td>
              <Table.Td>{f.holder}</Table.Td>
              <Table.Td>
                {f.changed_hands
                  ? 'Changed hands'
                  : f.control_bp !== null && f.control_bp !== undefined
                    ? `${Math.round(f.control_bp / 100)} (${f.control})`
                    : f.control || '—'}
              </Table.Td>
              <Table.Td>{shiftLabel(f.shift_bp)}</Table.Td>
              <Table.Td>
                <Group gap={4}>
                  {ours && (
                    <Button
                      size="compact-xs"
                      variant="subtle"
                      data-testid="explain-our-strength"
                      onClick={() =>
                        setExplain({
                          kind: 'strength',
                          plazaId: f.plaza_id,
                          title: `Our strength in ${f.plaza}`,
                        })
                      }
                    >
                      Our strength
                    </Button>
                  )}
                  {theirs && (
                    <Button
                      size="compact-xs"
                      variant="subtle"
                      data-testid="explain-their-strength"
                      onClick={() =>
                        setExplain({
                          kind: 'strength',
                          plazaId: f.plaza_id,
                          orgId: theirs.org_id,
                          title: `${theirs.name}'s strength in ${f.plaza}`,
                        })
                      }
                    >
                      Theirs
                    </Button>
                  )}
                  {w.months > 0 && (
                    <Button
                      size="compact-xs"
                      variant="subtle"
                      data-testid="explain-shift"
                      onClick={() =>
                        setExplain({
                          kind: 'shift',
                          plazaId: f.plaza_id,
                          title: `The shift in ${f.plaza}`,
                        })
                      }
                    >
                      Shift
                    </Button>
                  )}
                </Group>
              </Table.Td>
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
      {w.taken.length > 0 && (
        <Text size="sm">
          Changed hands: {w.taken.map((t) => `${t.plaza} to ${t.taker}`).join('; ')}
        </Text>
      )}
      {ours && active && (
        <Card withBorder data-testid="war-controls">
          <Stack gap="sm">
            <Text size="sm" fw={600}>
              How we fight
            </Text>
            <SegmentedControl
              aria-label="Intensity"
              data-testid="war-intensity"
              value={ours.intensity}
              onChange={(level) =>
                act.mutate({
                  kind: 'set_war_intensity',
                  war_id: w.id,
                  level: level as (typeof INTENSITIES)[number],
                })
              }
              data={INTENSITIES.map((v) => ({ value: v, label: intensityLabel(v) }))}
            />
            <Group align="end">
              <NumberInput
                label="Extra spending a month ($)"
                min={0}
                step={1000}
                value={spending ?? Math.round((ours.spending_cents ?? 0) / 100)}
                onChange={(v) => setSpending(typeof v === 'number' ? v : null)}
                data-testid="war-spending"
              />
              <Button
                variant="light"
                onClick={() =>
                  act.mutate({
                    kind: 'set_war_spending',
                    war_id: w.id,
                    monthly_cents: Math.round((spending ?? 0) * 100),
                  })
                }
                data-testid="war-spending-set"
              >
                Set spending
              </Button>
            </Group>
            <Text size="sm" data-testid="war-cost">
              Cost a month: {formatMoney(w.monthly_cost_cents ?? 0)}
              {w.months_of_cash !== null && w.months_of_cash !== undefined
                ? `; months of cash at this cost: ${w.months_of_cash >= 999 ? 'many' : w.months_of_cash}`
                : ''}
            </Text>
            <Group>
              <Button
                variant="outline"
                color="gray"
                disabled={w.truce_proposed}
                onClick={() => act.mutate({ kind: 'propose_truce', war_id: w.id })}
                data-testid="war-propose-truce"
              >
                {w.truce_proposed ? 'Truce proposed this month' : 'Send word: propose a truce'}
              </Button>
              <Button
                component={Link}
                to={`/game/${slug}/sitdowns?about=truce`}
                variant="outline"
                data-testid="war-sitdown"
              >
                Sit down over a truce
              </Button>
              {w.truce_offered && (
                <>
                  <Text size="sm">{theirs?.name} offers a truce.</Text>
                  <Button
                    size="xs"
                    onClick={() => act.mutate({ kind: 'answer_truce', war_id: w.id, accept: true })}
                    data-testid="war-accept-truce"
                  >
                    Accept
                  </Button>
                  <Button
                    size="xs"
                    variant="subtle"
                    onClick={() =>
                      act.mutate({ kind: 'answer_truce', war_id: w.id, accept: false })
                    }
                  >
                    Decline
                  </Button>
                </>
              )}
            </Group>
          </Stack>
        </Card>
      )}
      {messages.map((m, i) => (
        <Text key={i} size="sm" data-testid="war-message">
          {m}
        </Text>
      ))}
      {act.error && (
        <Text c="red" size="sm">
          {act.error.message}
        </Text>
      )}
      {explain && (
        <WarExplainDrawer
          slug={slug}
          warId={w.id}
          target={explain}
          title={explain.title}
          onClose={() => setExplain(null)}
        />
      )}
    </Stack>
  );
}
