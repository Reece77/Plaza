// Sit-downs (ADR PL-0023; PL-M15): the leader bargains with one counterpart at a time over a few
// rounds. Every label, fact, step, answer and mood comes from the API; nothing hidden reaches here
// and this screen computes nothing.
import {
  Alert,
  Badge,
  Button,
  Card,
  Checkbox,
  Group,
  Radio,
  SegmentedControl,
  Stack,
  Table,
  Text,
  Title,
} from '@mantine/core';
import { useState } from 'react';
import { useParams, useSearchParams } from 'react-router';
import { LoadError, Loading } from '../core/components/ScreenState';
import {
  useSitdownAction,
  useSitdowns,
  type OpenSitdownData,
  type SitdownActionBody,
  type SitdownsData,
} from '../lib/api';
import { endColour, matches, moodColour, targetKey, toggleMove } from '../lib/sitdowns';

const NO_ASK = 'none';

type Act = (body: SitdownActionBody) => void;

function Rounds({ rounds }: { rounds: OpenSitdownData['rounds'] }) {
  if (rounds.length === 0) return null;
  return (
    <Table withTableBorder aria-label="Rounds so far">
      <Table.Thead>
        <Table.Tr>
          <Table.Th>Round</Table.Th>
          <Table.Th>We</Table.Th>
          <Table.Th>Asked for</Table.Th>
          <Table.Th>Answer</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {rounds.map((r, i) => (
          <Table.Tr key={i} data-testid="sitdown-round">
            <Table.Td className="tst-num">{i + 1}</Table.Td>
            <Table.Td>{r.moves.join(', ')}</Table.Td>
            <Table.Td>{r.asked || '—'}</Table.Td>
            <Table.Td>{r.answer || '—'}</Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}

/** The round being prepared. Keyed by the round, so each one starts with nothing picked. */
function RoundForm({ s, busy, act }: { s: OpenSitdownData; busy: boolean; act: Act }) {
  const [moves, setMoves] = useState<string[]>([]);
  const [fact, setFact] = useState<string | null>(null);
  const [ask, setAsk] = useState(NO_ASK);
  const needsFact = moves.includes('reason') && fact === null;
  const play = () =>
    act({
      kind: 'sitdown_round',
      moves,
      fact: moves.includes('reason') && fact !== null ? Number(fact) : null,
      ask: ask === NO_ASK ? null : Number(ask),
    });
  return (
    <Stack gap="sm">
      <Checkbox.Group
        label={`What we do (up to ${s.moves_a_round})`}
        value={moves}
        onChange={(next) => {
          const changed = [...next, ...moves].find((m) => next.includes(m) !== moves.includes(m));
          if (changed) setMoves(toggleMove(moves, changed, s.moves_a_round));
        }}
      >
        <Group mt={6}>
          {s.moves.map((m) => (
            <Checkbox
              key={m.key}
              value={m.key}
              label={m.label}
              disabled={!m.available}
              data-testid={`move-${m.key}`}
            />
          ))}
        </Group>
      </Checkbox.Group>
      {moves.includes('reason') && (
        <Radio.Group label="The reason" value={fact} onChange={setFact}>
          <Stack gap={4} mt={6}>
            {s.facts.map((f) => (
              <Radio
                key={f.index}
                value={String(f.index)}
                label={f.named ? `${f.text} (already named)` : f.text}
                disabled={f.named}
                data-testid={`fact-${f.index}`}
              />
            ))}
          </Stack>
        </Radio.Group>
      )}
      <Radio.Group label="What we ask for" value={ask} onChange={setAsk}>
        <Stack gap={4} mt={6}>
          <Radio value={NO_ASK} label="Nothing yet" data-testid="ask-none" />
          {s.steps.map((step) => (
            <Radio
              key={step.index}
              value={String(step.index)}
              label={step.standing ? `${step.label} (stands)` : step.label}
              disabled={!step.can_ask}
              data-testid={`ask-${step.index}`}
            />
          ))}
        </Stack>
      </Radio.Group>
      <Group>
        <Button onClick={play} disabled={busy || needsFact} data-testid="sitdown-play">
          Play the round
        </Button>
        <Button
          variant="default"
          onClick={() => act({ kind: 'close_sitdown' })}
          disabled={busy}
          data-testid="sitdown-close"
        >
          {s.steps.some((x) => x.standing) ? 'Close on what stands' : 'Close with nothing agreed'}
        </Button>
      </Group>
    </Stack>
  );
}

function Current({ s, busy, act }: { s: OpenSitdownData; busy: boolean; act: Act }) {
  const standing = s.steps.find((x) => x.standing);
  return (
    <Card withBorder data-testid="sitdown-current">
      <Stack gap="sm">
        <Group justify="space-between">
          <Text fw={600}>
            {s.name}: {s.subject || s.about_label.toLowerCase()}
          </Text>
          <Group gap="xs">
            <Badge variant="light" color="gray" data-testid="sitdown-roundno">
              Round {s.round_no} of {s.rounds_in_all}
            </Badge>
            <Badge variant="light" color={moodColour(s.mood)} data-testid="sitdown-mood">
              {s.mood}
            </Badge>
          </Group>
        </Group>
        <Text size="sm" data-testid="sitdown-topic">
          {s.topic}
        </Text>
        <Text size="sm" data-testid="sitdown-standing">
          On the table: {standing ? standing.label.toLowerCase() : 'nothing yet'}.
        </Text>
        <Rounds rounds={s.rounds} />
        <RoundForm key={`${s.id}-${s.round_no}`} s={s} busy={busy} act={act} />
        <Text size="xs" c="dimmed">
          A refused ask costs their patience, one far too high costs more, and so does pressing. If
          they leave the table, what stands is lost.
        </Text>
      </Stack>
    </Card>
  );
}

function Counterparts({ data, busy, act }: { data: SitdownsData; busy: boolean; act: Act }) {
  const [params, setParams] = useSearchParams();
  const about = params.get('about');
  const kinds = [...new Map(data.counterparts.map((c) => [c.about, c.about_label])).entries()];
  const picked = about !== null && kinds.some(([k]) => k === about) ? about : null;
  const rows = data.counterparts.filter((c) => matches(c, picked));
  return (
    <Card withBorder>
      <Group justify="space-between" mb="xs">
        <Text fw={600}>Who we can sit down with</Text>
        <Text size="sm" c="dimmed" data-testid="sitdown-energy">
          Energy left this month: {data.energy_left}
        </Text>
      </Group>
      {kinds.length > 1 && (
        <SegmentedControl
          mb="xs"
          size="xs"
          aria-label="What it is about"
          value={picked ?? 'all'}
          onChange={(v) => setParams(v === 'all' ? {} : { about: v }, { replace: true })}
          data={[
            { value: 'all', label: 'All' },
            ...kinds.map(([value, label]) => ({ value, label })),
          ]}
        />
      )}
      {rows.length === 0 ? (
        <Text size="sm" c="dimmed">
          There is no one to bargain with now.
        </Text>
      ) : (
        <Table striped withTableBorder aria-label="Who we can sit down with">
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Counterpart</Table.Th>
              <Table.Th>About</Table.Th>
              <Table.Th>Energy</Table.Th>
              <Table.Th />
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {rows.map((c) => (
              <Table.Tr key={targetKey(c)} data-testid="counterpart-row">
                <Table.Td>{c.name}</Table.Td>
                <Table.Td>
                  {c.about_label}
                  {c.subject ? `: ${c.subject}` : ''}
                </Table.Td>
                <Table.Td className="tst-num">{c.energy}</Table.Td>
                <Table.Td>
                  {c.open ? (
                    <Button
                      size="compact-xs"
                      variant="light"
                      disabled={busy}
                      aria-label={`Sit down with ${c.name}: ${c.about_label}`}
                      onClick={() =>
                        act({
                          kind: 'open_sitdown',
                          about: c.about,
                          subject_id: c.subject_id,
                          member_id: c.member_id,
                        })
                      }
                      data-testid={`sit-${targetKey(c)}`}
                    >
                      Sit down
                    </Button>
                  ) : (
                    <Text size="xs" c="dimmed">
                      {c.why_not}
                    </Text>
                  )}
                </Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      )}
      <Text size="xs" c="dimmed" mt="xs">
        After a sit-down the same counterpart waits {data.wait_months} months, or{' '}
        {data.walkout_wait_months} if they left the table.
      </Text>
    </Card>
  );
}

function Agreements({ terms }: { terms: SitdownsData['terms'] }) {
  return (
    <Card withBorder>
      <Text fw={600} mb="xs">
        Agreements that run
      </Text>
      {terms.length === 0 ? (
        <Text size="sm" c="dimmed">
          None. A truce agreed at a sit-down is listed with the war it ended.
        </Text>
      ) : (
        <Stack gap={4}>
          {terms.map((t) => (
            <Text size="sm" key={`${t.about}-${t.name}-${t.subject}`} data-testid="sitdown-term">
              {t.name}: {t.text.toLowerCase()}
              {t.until_label
                ? `, from ${t.from_label} to ${t.until_label}`
                : ` on ${t.subject}, until the vote`}
              .
            </Text>
          ))}
        </Stack>
      )}
    </Card>
  );
}

function Results({ results }: { results: SitdownsData['results'] }) {
  if (results.length === 0) return null;
  return (
    <Card withBorder>
      <Text fw={600} mb="xs">
        Past sit-downs
      </Text>
      <Stack gap={4}>
        {results.map((r) => (
          <Group key={r.id} gap="xs" data-testid="sitdown-result">
            <Badge size="sm" variant="light" color={endColour(r.end)}>
              {r.end === 'walked' ? 'they left' : r.end}
            </Badge>
            <Text size="sm">
              {r.date_label}, {r.name} ({r.about_label.toLowerCase()}): {r.text}
            </Text>
          </Group>
        ))}
      </Stack>
    </Card>
  );
}

export function SitdownsScreen() {
  const { slug = '' } = useParams();
  const sitdowns = useSitdowns(slug);
  const action = useSitdownAction(slug);
  if (sitdowns.isPending) return <Loading />;
  if (!sitdowns.data) return <LoadError title="Sit-downs" error={sitdowns.error} />;
  const data = sitdowns.data;
  const busy = action.isPending;
  const act: Act = (body) => action.mutate(body);
  return (
    <Stack gap="md">
      <Title order={2}>Sit-downs</Title>
      <div aria-live="polite">
        {action.error && (
          <Alert color="red" data-testid="sitdown-error">
            {action.error.message}
          </Alert>
        )}
        {action.data && action.data.messages.length > 0 && !action.error && (
          <Alert color="blue" data-testid="sitdown-message">
            {action.data.messages.join(' ')}
          </Alert>
        )}
      </div>
      {data.current ? (
        <Current s={data.current} busy={busy} act={act} />
      ) : (
        <Counterparts data={data} busy={busy} act={act} />
      )}
      <Agreements terms={data.terms} />
      <Results results={data.results} />
    </Stack>
  );
}
