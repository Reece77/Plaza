import { Anchor, Box, Button, Card, Group, Text, Title } from '@mantine/core';
import { useState } from 'react';
import { Link, useParams } from 'react-router';
import { Explain } from '../components/Explain';
import { HeatBand, HeatExplainDrawer } from '../components/HeatExplain';
import { ScoreCard } from '../components/ScoreCard';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoney } from '../core/lib/format';
import {
  useAdvance,
  useGameState,
  useOrganisation,
  useScore,
  useShipments,
  useWars,
  type War,
} from '../lib/api';
import { stageLabel } from '../lib/agency';
import { intensityLabel } from '../lib/conflict';
import { confidenceText } from '../lib/council';
import { bandLabel, trendLabel } from '../lib/heat';
import { percent } from '../lib/orgTree';

// How an ended campaign is named (PL-M19: a lawful exit has its own).
const endLabel = (status: string) =>
  status === 'lawful_exit' ? 'Lawful exit' : 'Campaign complete';

export function OverviewScreen() {
  const { slug = '' } = useParams();
  const game = useGameState(slug);
  const advance = useAdvance(slug);
  const org = useOrganisation(slug);
  const shipments = useShipments(slug);
  const wars = useWars(slug); // PL-M7b
  const score = useScore(slug, game.data !== undefined && game.data.status !== 'active'); // PL-M19
  const [heatOpen, setHeatOpen] = useState(false); // PL-M5a
  if (game.isPending) return <Loading />;
  if (!game.data) return <LoadError title="Overview" error={game.error} />;
  const g = game.data;
  const ended = g.status !== 'active';
  return (
    <>
      <Title order={2} mb="md">
        Overview
      </Title>
      <Group align="stretch">
        <Card withBorder miw={200}>
          <Text c="dimmed" size="sm">
            Date
          </Text>
          <Text size="xl" fw={600} data-testid="overview-date">
            {ended ? (g.ended_date_label ?? g.last_date_label) : g.date_label}
          </Text>
          <Text c="dimmed" size="xs">
            {ended ? endLabel(g.status) : `Campaign ends ${g.last_date_label}`}
          </Text>
        </Card>
        <Card withBorder miw={200}>
          <Text c="dimmed" size="sm">
            Dirty cash <Explain kpi="dirty_cash_cents" label="dirty cash" />
          </Text>
          <Text
            size="xl"
            fw={600}
            className="tst-num"
            c={g.dirty_cash_cents < 0 ? 'red' : undefined}
            data-testid="dirty-cash"
          >
            {formatMoney(g.dirty_cash_cents)}
          </Text>
        </Card>
        <Card withBorder miw={200}>
          <Text c="dimmed" size="sm">
            Clean cash <Explain kpi="clean_cash_cents" label="clean cash" />
          </Text>
          <Text size="xl" fw={600} className="tst-num" data-testid="clean-cash">
            {formatMoney(g.clean_cash_cents)}
          </Text>
        </Card>
        <Card withBorder miw={200}>
          <Text c="dimmed" size="sm">
            Members
          </Text>
          <Text size="xl" fw={600} className="tst-num" data-testid="members">
            {g.members}
          </Text>
        </Card>
        <Card withBorder miw={200}>
          <Text c="dimmed" size="sm">
            Payroll a month
          </Text>
          <Text size="xl" fw={600} className="tst-num" data-testid="payroll">
            {formatMoney(g.payroll_cents)}
          </Text>
        </Card>
        <Card withBorder miw={200}>
          <Text c="dimmed" size="sm">
            Coordination
          </Text>
          <Text size="xl" fw={600} className="tst-num" data-testid="coordination">
            {org.data ? percent(org.data.coordination_bp) : '…'}
          </Text>
          <Text c="dimmed" size="xs">
            Of each month not lost to secrecy and depth
          </Text>
        </Card>
        <Card withBorder miw={200}>
          <Text c="dimmed" size="sm">
            Territory
          </Text>
          <Text size="xl" fw={600} className="tst-num" data-testid="plazas-held">
            {g.plazas_held} held
          </Text>
          <Text
            size="xs"
            c={g.plazas_contested > 0 ? 'red' : 'dimmed'}
            data-testid="plazas-contested"
          >
            {g.plazas_contested} contested · {formatMoney(g.plaza_tax_cents)} tax a month
          </Text>
        </Card>
        <Card withBorder miw={200}>
          <Text c="dimmed" size="sm">
            Sales last month
          </Text>
          <Text size="xl" fw={600} className="tst-num" data-testid="production-sales">
            {formatMoney(g.sales_cents)}
          </Text>
          <Text size="xs" c={g.margin_cents < 0 ? 'red' : 'dimmed'} data-testid="production-margin">
            {formatMoney(g.margin_cents)} margin after supply, running costs and logistics
          </Text>
          <Text size="xs" c="dimmed" data-testid="production-lots">
            {g.sites} {g.sites === 1 ? 'site' : 'sites'} · {g.output_lots} lots made · {g.lots_sold}{' '}
            sold last month
          </Text>
        </Card>
        <Card withBorder miw={200} data-testid="overview-books">
          <Text c="dimmed" size="sm">
            Books <Explain kpi="clean_cash_cents" label="clean cash" />
          </Text>
          <Text size="xl" fw={600} className="tst-num" data-testid="books-clean-cash">
            {formatMoney(g.clean_cash_cents)}
          </Text>
          <Text size="xs" c="dimmed" data-testid="books-laundered">
            {formatMoney(g.laundered_cents)} laundered last month ·{' '}
            {(g.capacity_used_bp / 100).toFixed(0)}% of capacity
          </Text>
          <Text size="xs" c={g.debt_cents > 0 ? 'orange' : 'dimmed'} data-testid="books-debt">
            {formatMoney(g.debt_cents)} owed to financiers
          </Text>
        </Card>
        <Card withBorder miw={200} data-testid="overview-logistics">
          <Text c="dimmed" size="sm">
            Logistics last month
          </Text>
          <Text size="xl" fw={600} className="tst-num" data-testid="logistics-shipped">
            {shipments.data ? `${shipments.data.lots_shipped} lots shipped` : '…'}
          </Text>
          {shipments.data && (
            <>
              <Text size="xs" c="dimmed" data-testid="logistics-cash">
                {formatMoney(shipments.data.cash_home_cents)} cash home ·{' '}
                {formatMoney(shipments.data.cash_away_cents)} away
              </Text>
              <Text
                size="xs"
                c={shipments.data.lots_lost + shipments.data.cash_lost_cents > 0 ? 'red' : 'dimmed'}
                data-testid="logistics-lost"
              >
                {shipments.data.lots_lost} lots and {formatMoney(shipments.data.cash_lost_cents)}{' '}
                lost · {shipments.data.in_transit.filter((c) => c.named).length} named on the road
              </Text>
            </>
          )}
        </Card>
        <Card withBorder miw={200} data-testid="overview-council">
          <Text c="dimmed" size="sm">
            Council
          </Text>
          <Text
            size="xl"
            fw={600}
            className="tst-num"
            c={g.months_low > 0 ? 'red' : undefined}
            data-testid="council-mean-confidence"
          >
            {g.mean_confidence === null
              ? 'No seats'
              : `${confidenceText(g.mean_confidence)} confidence`}
          </Text>
          <Text size="xs" c={g.months_low > 0 ? 'red' : 'dimmed'} data-testid="council-months-low">
            {g.council_seats} {g.council_seats === 1 ? 'seat' : 'seats'} · {g.months_low}{' '}
            {g.months_low === 1 ? 'month' : 'months'} below the line
          </Text>
          <Text size="xs" c="dimmed" data-testid="council-next-meeting">
            Next meeting {g.next_meeting_label}
          </Text>
        </Card>
        <Card withBorder miw={200} data-testid="overview-heat">
          <Group justify="space-between">
            <Text c="dimmed" size="sm">
              Heat
            </Text>
            <Button
              size="compact-xs"
              variant="subtle"
              data-testid="overview-heat-explain"
              onClick={() => setHeatOpen(true)}
            >
              Explain
            </Button>
          </Group>
          <Group gap="xs" mt={4}>
            <HeatBand band={g.heat_band} testId="overview-heat-band" />
            <Text size="sm">{trendLabel(g.heat_trend)}</Text>
          </Group>
          <Text size="xs" c="dimmed" mt={4} data-testid="overview-press-band">
            Press attention: {bandLabel(g.press_band).toLowerCase()}
          </Text>
        </Card>
        <Card withBorder miw={200} data-testid="overview-cases">
          <Text c="dimmed" size="sm">
            Cases
          </Text>
          <Text size="lg" fw={600} data-testid="overview-cases-open">
            {g.cases_open ?? 0} known
          </Text>
          <Text size="xs" c="dimmed">
            {g.cases_furthest ? `Furthest: ${stageLabel(g.cases_furthest)}` : 'None at any stage'}
            {(g.cases_warned ?? 0) > 0 ? ` · ${g.cases_warned} ending soon` : ''}
          </Text>
          {g.leader_in_custody && (
            <Text size="xs" c="red" data-testid="overview-custody">
              The leader is in custody
            </Text>
          )}
          <Anchor component={Link} to={`/game/${slug}/investigations`} size="xs">
            Investigations
          </Anchor>
        </Card>
        <Card withBorder miw={200} data-testid="overview-inbox">
          <Text c="dimmed" size="sm">
            Inbox
          </Text>
          <Text size="lg" fw={600} data-testid="overview-inbox-unread">
            {g.inbox_unread ?? 0} to answer
          </Text>
          {g.critical_event_id != null && (
            <Text size="xs" c="red" data-testid="overview-critical">
              A critical event waits: Continue is refused until it is answered
            </Text>
          )}
          <Anchor component={Link} to={`/game/${slug}/inbox`} size="xs">
            Inbox
          </Anchor>
        </Card>
        <WarsCard slug={slug} wars={wars.data?.wars ?? []} />
      </Group>
      {heatOpen && (
        <HeatExplainDrawer
          slug={slug}
          target={{ kind: 'organisation' }}
          title="The organisation's heat"
          onClose={() => setHeatOpen(false)}
        />
      )}
      {score.data && (
        <Box mt="md">
          <ScoreCard score={score.data} />
        </Box>
      )}
      <Group mt="lg">
        <Button
          onClick={() => advance.mutate()}
          loading={advance.isPending}
          disabled={ended || g.critical_event_id != null}
          data-testid="overview-continue"
        >
          {ended ? endLabel(g.status) : 'Continue'}
        </Button>
      </Group>
    </>
  );
}

// PL-M7b: the player's active wars, each with its intensity and the rival.
function WarsCard({ slug, wars }: { slug: string; wars: War[] }) {
  const ours = wars.filter((w) => w.status === 'active' && w.player_role !== 'none');
  return (
    <Card withBorder miw={200} data-testid="overview-wars">
      <Text c="dimmed" size="sm">
        Wars
      </Text>
      <Text size="lg" fw={600} data-testid="overview-wars-count">
        {ours.length === 0 ? 'At peace' : `${ours.length} active`}
      </Text>
      {ours.slice(0, 3).map((w) => {
        const them = w.player_role === 'attacker' ? w.defender : w.attacker;
        const us = w.player_role === 'attacker' ? w.attacker : w.defender;
        return (
          <Anchor
            key={w.id}
            component={Link}
            to={`/game/${slug}/wars/${w.id}`}
            size="xs"
            display="block"
            data-testid="overview-war"
          >
            {them.name}: {intensityLabel(us.intensity).toLowerCase()}
          </Anchor>
        );
      })}
    </Card>
  );
}
