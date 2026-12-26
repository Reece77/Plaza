// The Council (spec 11.1; ADR PL-0007; PL-M6): the plaza holders who sit on it, each with their
// confidence in the leader and its Explain; the tribute rule and expansion mandate; the agenda
// the November council phase opens, with each motion's predicted range, pass chance and the
// leader's proposal and lobbying (or, once the player is deposed, their own vote); the minutes
// of past meetings; challenges and splinters. Every number comes from the API.
import {
  Alert,
  Badge,
  Button,
  Card,
  Group,
  NumberInput,
  Select,
  SimpleGrid,
  Stack,
  Text,
  Title,
} from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState } from 'react';
import { Link, useParams } from 'react-router';
import { CouncilExplainDrawer } from '../components/CouncilExplain';
import { SuccessionPanel } from '../components/SuccessionPanel'; // PL-M18
import { DataTable } from '../components/DataTable';
import { ExplainButton } from '../components/SupplyExplain';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoney } from '../core/lib/format';
import {
  useCouncil,
  useCouncilAction,
  type CouncilActionBody,
  type CouncilData,
  type CouncilExplainTarget,
  type CouncilMember,
  type Motion,
} from '../lib/api';
import {
  MOTION_TITLE,
  confidenceColour,
  confidenceText,
  monthName,
  motionValue,
  pct,
  predictedRange,
  rateChoices,
  trendText,
  voteLabel,
} from '../lib/council';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';

type Act = (body: CouncilActionBody) => void;
type Explain = { target: CouncilExplainTarget; title: string };

const memberHelper = createColumnHelper<GameTableFeatures, CouncilMember>();

function Stat({
  label,
  value,
  note,
  testId,
  colour,
}: {
  label: string;
  value: string;
  note?: string;
  testId: string;
  colour?: string;
}) {
  return (
    <Card withBorder miw={180}>
      <Text c="dimmed" size="sm">
        {label}
      </Text>
      <Text size="xl" fw={600} className="tst-num" c={colour} data-testid={testId}>
        {value}
      </Text>
      {note && (
        <Text c="dimmed" size="xs">
          {note}
        </Text>
      )}
    </Card>
  );
}

function AppointForm({ council, act, busy }: { council: CouncilData; act: Act; busy: boolean }) {
  const [plaza, setPlaza] = useState<string | null>(null);
  const [person, setPerson] = useState<string | null>(null);
  const plazaOk = plaza && council.appointable_plazas.some((p) => String(p.id) === plaza);
  const personOk = person && council.eligible_holders.some((p) => String(p.id) === person);
  return (
    <Card withBorder data-testid="appoint-form">
      <Title order={4} mb="xs">
        Appoint a plaza holder
      </Title>
      <Text size="xs" c="dimmed" mb="xs">
        A holder runs a plaza for the organisation, keeps a share of its tax and sits on the
        council. Plazas the leader holds directly beyond the first few lose control each month.
      </Text>
      <Group align="flex-end" wrap="nowrap">
        <Select
          label="Plaza"
          data={council.appointable_plazas.map((p) => ({ value: String(p.id), label: p.name }))}
          value={plazaOk ? plaza : null}
          onChange={setPlaza}
          placeholder={council.appointable_plazas.length ? 'Choose a plaza' : 'No plaza to fill'}
          allowDeselect={false}
          data-testid="appoint-plaza"
        />
        <Select
          label="Member"
          data={council.eligible_holders.map((p) => ({ value: String(p.id), label: p.name }))}
          value={personOk ? person : null}
          onChange={setPerson}
          placeholder={
            council.eligible_holders.length ? 'Choose a member' : 'No lieutenant is free'
          }
          allowDeselect={false}
          searchable
          data-testid="appoint-person"
        />
        <Button
          size="xs"
          disabled={busy || !plazaOk || !personOk}
          onClick={() => {
            if (plazaOk && personOk)
              act({ kind: 'appoint_holder', plaza_id: Number(plaza), person_id: Number(person) });
          }}
          data-testid="appoint-submit"
        >
          Appoint
        </Button>
      </Group>
    </Card>
  );
}

function ProposeControl({
  motion,
  council,
  act,
  busy,
}: {
  motion: Motion;
  council: CouncilData;
  act: Act;
  busy: boolean;
}) {
  const [value, setValue] = useState<number>(motion.proposal);
  if (motion.kind === 'tribute') {
    const choices = rateChoices(council.min_rate_bp, council.max_rate_bp, council.step_bp);
    return (
      <Group align="flex-end" wrap="nowrap">
        <Select
          size="xs"
          label="Propose a tribute rule"
          data={choices.map((bp) => ({ value: String(bp), label: pct(bp) }))}
          value={String(value)}
          onChange={(v) => v && setValue(Number(v))}
          allowDeselect={false}
          data-testid={`propose-value-${motion.id}`}
        />
        <Button
          size="xs"
          disabled={busy || value === motion.proposal}
          onClick={() => act({ kind: 'propose', motion_id: motion.id, value })}
          data-testid={`propose-submit-${motion.id}`}
        >
          Propose
        </Button>
      </Group>
    );
  }
  return (
    <Group align="flex-end" wrap="nowrap">
      <NumberInput
        size="xs"
        label="Propose claims next year"
        min={0}
        max={council.max_mandate}
        value={value}
        onChange={(v) => setValue(typeof v === 'number' ? v : 0)}
        data-testid={`propose-value-${motion.id}`}
      />
      <Button
        size="xs"
        disabled={busy || value === motion.proposal}
        onClick={() => act({ kind: 'propose', motion_id: motion.id, value })}
        data-testid={`propose-submit-${motion.id}`}
      >
        Propose
      </Button>
    </Group>
  );
}

function MotionCard({
  motion,
  council,
  playerId,
  act,
  busy,
  explain,
}: {
  motion: Motion;
  council: CouncilData;
  playerId: number | undefined;
  act: Act;
  busy: boolean;
  explain: (e: Explain) => void;
}) {
  const { slug = '' } = useParams();
  const leader = council.standing === 'leader';
  const open = motion.status === 'open';
  const mySeat = motion.seats.find((s) => s.person_id === playerId);
  return (
    <Card withBorder data-testid={`motion-${motion.id}`}>
      <Group justify="space-between" mb={4}>
        <Text fw={600}>
          {MOTION_TITLE[motion.kind]}
          {motion.kind === 'remove_leader' && `: ${motion.subject_name}`}
        </Text>
        <Badge
          variant="light"
          color={open ? 'blue' : motion.status === 'passed' ? 'green' : 'gray'}
          data-testid={`motion-status-${motion.id}`}
        >
          {open ? 'Open' : motion.status === 'passed' ? 'Passed' : 'Failed'}
        </Badge>
      </Group>
      <Text size="sm" data-testid={`motion-proposal-${motion.id}`}>
        Proposed: {motionValue(motion.kind, motion.proposal)}; if it fails:{' '}
        {motionValue(motion.kind, motion.standing)}. Needs {pct(motion.threshold_bp)} of the weight.
      </Text>
      {open ? (
        <Text size="sm" mt={4}>
          Predicted yes:{' '}
          <span className="tst-num" data-testid={`motion-range-${motion.id}`}>
            {predictedRange(motion.low_bp, motion.high_bp)}
          </span>
          ; chance it passes{' '}
          <span className="tst-num" data-testid={`motion-pass-${motion.id}`}>
            {pct(motion.pass_bp)}
          </span>{' '}
          <ExplainButton
            label={`motion ${motion.id}`}
            onClick={() =>
              explain({
                target: { kind: 'motion', motionId: motion.id },
                title: MOTION_TITLE[motion.kind],
              })
            }
            testId={`explain-motion-${motion.id}`}
          />
        </Text>
      ) : (
        <Text size="sm" mt={4} data-testid={`motion-minutes-${motion.id}`}>
          Decided {motion.resolved_label}: {motion.yes_weight} for, {motion.no_weight} against.
        </Text>
      )}
      {open && leader && motion.kind !== 'remove_leader' && (
        <ProposeControl
          key={`${motion.id}-${motion.proposal}`}
          motion={motion}
          council={council}
          act={act}
          busy={busy}
        />
      )}
      {open && !leader && mySeat && motion.subject_id !== playerId && (
        <Group mt="xs">
          <Text size="sm">Your vote:</Text>
          <Button
            size="xs"
            variant={mySeat.fixed === 1 ? 'filled' : 'light'}
            disabled={busy}
            onClick={() => act({ kind: 'cast_vote', motion_id: motion.id, yes: true })}
            data-testid={`vote-yes-${motion.id}`}
          >
            Yes
          </Button>
          <Button
            size="xs"
            variant={mySeat.fixed === 0 ? 'filled' : 'light'}
            disabled={busy}
            onClick={() => act({ kind: 'cast_vote', motion_id: motion.id, yes: false })}
            data-testid={`vote-no-${motion.id}`}
          >
            No
          </Button>
        </Group>
      )}
      <Stack gap={2} mt="xs">
        {motion.seats.map((s) => (
          <Group key={s.person_id} justify="space-between" wrap="nowrap" data-testid="motion-seat">
            <Text size="xs">
              {s.name}{' '}
              <Text span size="xs" c="dimmed">
                weight {s.weight}
                {s.paid && ' · paid'}
                {s.sitdown && ' · sat down'}
              </Text>
            </Text>
            <Group gap={6} wrap="nowrap">
              <Text size="xs" className="tst-num">
                {open
                  ? s.fixed !== -1
                    ? voteLabel(s.fixed)
                    : pct(s.chance_bp)
                  : voteLabel(s.vote)}
              </Text>
              {open && leader && s.fixed === -1 && (
                <>
                  <Button
                    size="compact-xs"
                    variant="light"
                    disabled={busy || s.paid}
                    onClick={() =>
                      act({
                        kind: 'lobby',
                        motion_id: motion.id,
                        person_id: s.person_id,
                        method: 'payment',
                      })
                    }
                    data-testid={`lobby-pay-${motion.id}-${s.person_id}`}
                  >
                    Pay {formatMoney(council.payment_cents)}
                  </Button>
                  <Button
                    size="compact-xs"
                    variant="light"
                    disabled={busy || s.sitdown || council.sitdowns_left <= 0}
                    onClick={() =>
                      act({
                        kind: 'lobby',
                        motion_id: motion.id,
                        person_id: s.person_id,
                        method: 'sitdown',
                      })
                    }
                    data-testid={`lobby-sit-${motion.id}-${s.person_id}`}
                  >
                    Send word
                  </Button>
                  <Button
                    component={Link}
                    to={`/game/${slug}/sitdowns?about=council`}
                    size="compact-xs"
                    variant="subtle"
                    aria-label={`Sit down with ${s.name}`}
                    data-testid={`council-sitdown-${motion.id}-${s.person_id}`}
                  >
                    Sit down
                  </Button>
                </>
              )}
            </Group>
          </Group>
        ))}
      </Stack>
    </Card>
  );
}

export function CouncilScreen() {
  const { slug = '' } = useParams();
  const council = useCouncil(slug);
  const action = useCouncilAction(slug);
  const [explain, setExplain] = useState<Explain | null>(null);
  const members = useMemo(() => council.data?.members ?? [], [council.data]);
  const leader = council.data?.standing === 'leader';
  const lowLine = council.data?.low_line ?? 0;
  const act: Act = (body) => action.mutate(body);
  const busy = action.isPending;
  const columns = useMemo(
    () =>
      memberHelper.columns([
        memberHelper.accessor('name', {
          header: 'Holder',
          cell: (c) => (
            <Link to={`/game/${slug}/people/${c.row.original.person_id}`}>
              {c.getValue()}
              {c.row.original.is_player && ' (you)'}
            </Link>
          ),
        }),
        memberHelper.accessor('plaza_name', { header: 'Plaza' }),
        memberHelper.accessor((m) => (m.seated ? 'Seated' : ''), { id: 'seated', header: 'Seat' }),
        memberHelper.accessor('weight', {
          header: 'Weight',
          cell: ({ getValue }) => <span className="tst-num">{getValue()}</span>,
        }),
        memberHelper.accessor((m) => m.confidence ?? -1, {
          id: 'confidence',
          header: 'Confidence',
          cell: (c) => {
            const m = c.row.original;
            if (m.confidence === null) return <span className="tst-num">—</span>;
            return (
              <span className="tst-num" data-testid={`confidence-${m.person_id}`}>
                <Text span size="sm" c={confidenceColour(m.confidence, lowLine)}>
                  {confidenceText(m.confidence)}
                </Text>{' '}
                <Text span size="xs" c="dimmed">
                  {trendText(m.trend)}
                </Text>{' '}
                <ExplainButton
                  label={`${m.name}'s confidence`}
                  onClick={() =>
                    setExplain({
                      target: { kind: 'confidence', personId: m.person_id },
                      title: `${m.name}: confidence`,
                    })
                  }
                  testId={`explain-confidence-${m.person_id}`}
                />
              </span>
            );
          },
        }),
        memberHelper.accessor('earnings_cents', {
          header: 'Tax last month',
          cell: (c) => (
            <span className="tst-num">
              {formatMoney(c.getValue())}{' '}
              <ExplainButton
                label={`${c.row.original.plaza_name} tribute`}
                onClick={() =>
                  setExplain({
                    target: { kind: 'tribute', plazaId: c.row.original.plaza_id },
                    title: `${c.row.original.plaza_name}: tribute`,
                  })
                }
                testId={`explain-tribute-${c.row.original.plaza_id}`}
              />
            </span>
          ),
        }),
        memberHelper.accessor('share_cents', {
          header: 'Their share',
          cell: ({ getValue }) => <span className="tst-num">{formatMoney(getValue())}</span>,
        }),
        memberHelper.accessor('tribute_cents', {
          header: 'Tribute',
          cell: ({ getValue }) => <span className="tst-num">{formatMoney(getValue())}</span>,
        }),
        memberHelper.accessor('share_12_cents', {
          header: 'Share, 12 months',
          cell: (c) => (
            <span className="tst-num">
              {formatMoney(c.getValue())} of {formatMoney(c.row.original.expected_12_cents)}
            </span>
          ),
        }),
        memberHelper.accessor('since_label', { header: 'Since' }),
        memberHelper.display({
          id: 'remove',
          header: '',
          cell: (c) =>
            leader &&
            !c.row.original.is_player && (
              <Button
                size="compact-xs"
                variant="subtle"
                color="red"
                disabled={busy}
                onClick={() => act({ kind: 'remove_holder', plaza_id: c.row.original.plaza_id })}
                data-testid={`remove-holder-${c.row.original.plaza_id}`}
              >
                Remove
              </Button>
            ),
        }),
      ]),
    // `act` is a fresh closure each render; it only calls the stable mutation.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [slug, leader, lowLine, busy],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: members,
    getRowId: (row) => String(row.plaza_id),
  });
  if (council.isPending) return <Loading />;
  if (!council.data) return <LoadError title="Council" error={council.error} />;
  const c = council.data;
  const playerId = c.members.find((m) => m.is_player)?.person_id;
  const low = c.mean_confidence !== null && c.mean_confidence < c.low_line;
  return (
    <>
      <Title order={2} mb="xs">
        Council
      </Title>
      <Text size="sm" c="dimmed" mb="md">
        Figures for <span data-testid="council-date">{c.date_label}</span>. The agenda opens in{' '}
        {monthName(c.agenda_month)}; the council meets in {monthName(c.meeting_month)}.{' '}
        {c.standing === 'leader' ? (
          <>You lead the council.</>
        ) : (
          <span data-testid="council-deposed">
            You were deposed: {c.leader_name} leads, and you hold your home plaza. Your share in the
            purse: {formatMoney(c.purse_cents)}.
          </span>
        )}
      </Text>
      {c.game_over && (
        <Alert color="red" mb="md" data-testid="council-game-over">
          {c.game_over === 'player_captured'
            ? 'You were convicted while a plaza holder: your part in the organisation is over.'
            : 'No successor could be found: the organisation has no leader.'}
        </Alert>
      )}
      {action.error && (
        <Alert color="red" mb="md" data-testid="council-error">
          {action.error.message}
        </Alert>
      )}
      <Group align="stretch" mb="md">
        <Stat
          label="Tribute rule"
          value={pct(c.rate_bp)}
          note={c.rate_set_label ? `Set ${c.rate_set_label}` : 'The opening rule'}
          testId="council-rate"
        />
        <Stat
          label="Expansion mandate"
          value={`${c.claims_this_year} of ${c.mandate}`}
          note="Plazas claimed this year, of those approved"
          testId="council-mandate"
          colour={c.claims_this_year > c.mandate ? 'orange' : undefined}
        />
        <Stat label="Seats" value={`${c.seats_filled} of ${c.max_seats}`} testId="council-seats" />
        <Stat
          label="Mean confidence"
          value={confidenceText(c.mean_confidence)}
          note={`${c.months_low} of ${c.low_months} months under ${c.low_line.toFixed(0)}`}
          testId="council-mean"
          colour={low ? 'red' : undefined}
        />
        <Stat
          label="Sit-downs left"
          value={String(c.sitdowns_left)}
          note="For this meeting"
          testId="council-sitdowns"
        />
      </Group>
      <Title order={3} mb="xs">
        Holders
      </Title>
      <Card withBorder p={0} mb="md">
        <DataTable
          table={table}
          label="Plaza holders"
          rowTestId="holder-row"
          empty="No plaza holders. Appoint a lieutenant to a plaza you hold."
        />
      </Card>
      {leader && <AppointForm council={c} act={act} busy={busy} />}
      {leader && <SuccessionPanel slug={slug} />} {/* PL-M18 */}
      <Title order={3} mt="md" mb="xs">
        Agenda
      </Title>
      {c.agenda.length === 0 ? (
        <Text size="sm" c="dimmed" data-testid="agenda-empty">
          Nothing on the agenda. It opens in {monthName(c.agenda_month)}.
        </Text>
      ) : (
        <SimpleGrid cols={2} mb="md">
          {c.agenda.map((m) => (
            <MotionCard
              key={m.id}
              motion={m}
              council={c}
              playerId={playerId}
              act={act}
              busy={busy}
              explain={setExplain}
            />
          ))}
        </SimpleGrid>
      )}
      {c.challenges.length > 0 && (
        <>
          <Title order={3} mt="md" mb="xs">
            Challenges
          </Title>
          <Stack gap={4} mb="md">
            {c.challenges.map((ch) => (
              <Text size="sm" key={ch.id} data-testid="challenge-row">
                {ch.opened_label}: {ch.challenger_name} of {ch.plaza_name} challenged the leader
                {' — '}
                {ch.status === 'open'
                  ? 'to be decided'
                  : `${ch.status}${ch.resolved_label ? ` (${ch.resolved_label})` : ''}`}
              </Text>
            ))}
          </Stack>
        </>
      )}
      {c.splinters.length > 0 && (
        <>
          <Title order={3} mt="md" mb="xs">
            Splinters
          </Title>
          <Stack gap={4} mb="md">
            {c.splinters.map((s) => (
              <Text size="sm" key={s.id} data-testid="splinter-row">
                {s.split_label}: {s.leader_name} split away with {s.members}{' '}
                {s.members === 1 ? 'member' : 'members'} and holds {s.plaza_name}, unaligned.
              </Text>
            ))}
          </Stack>
        </>
      )}
      {c.past.length > 0 && (
        <>
          <Title order={3} mt="md" mb="xs">
            Minutes
          </Title>
          <SimpleGrid cols={2}>
            {c.past.map((m) => (
              <MotionCard
                key={m.id}
                motion={m}
                council={c}
                playerId={playerId}
                act={act}
                busy={busy}
                explain={setExplain}
              />
            ))}
          </SimpleGrid>
        </>
      )}
      {explain && (
        <CouncilExplainDrawer
          slug={slug}
          target={explain.target}
          title={explain.title}
          onClose={() => setExplain(null)}
        />
      )}
    </>
  );
}
