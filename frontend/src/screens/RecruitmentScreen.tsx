import {
  Alert,
  Badge,
  Button,
  Card,
  Group,
  NumberInput,
  SegmentedControl,
  Select,
  SimpleGrid,
  Stack,
  Table,
  Text,
  Title,
} from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useState } from 'react';
import { useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { AttributeRange } from '../core/components/AttributeRange';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoney } from '../core/lib/format';
import {
  useAct,
  useOfferHint,
  usePeople,
  useRecruitment,
  type ActionBody,
  type Offer,
  type Pool,
  type Recruit,
  type RecruitmentData,
} from '../lib/api';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';
import { AreaOwner } from '../components/AreaOwner';

// Recruitment (spec 5.6, 17; PL-M1b): regional pools worked by a sponsor, recruits as the
// organisation knows them (ranges only), offers and the pay policy. Every number comes from
// the API; this screen only formats it and sends the player's actions.

const pct = (bp: number) => `${(bp / 100).toFixed(0)}%`;

function useAction(slug: string) {
  const act = useAct(slug);
  const [messages, setMessages] = useState<string[]>([]);
  const run = (body: ActionBody) =>
    act.mutate(body, { onSuccess: (out) => setMessages(out.messages) });
  return { run, act, messages };
}

function ErrorLine({ error }: { error: Error | null }) {
  if (!error) return null;
  return (
    <Alert color="red" variant="light" data-testid="action-error">
      {error.message}
    </Alert>
  );
}

function PayPolicy({ slug, data }: { slug: string; data: RecruitmentData }) {
  const { run, act } = useAction(slug);
  const [mode, setMode] = useState(data.policy_mode);
  const [percent, setPercent] = useState<number>(data.policy_pct_bp / 100);
  const lo = data.policy_min_bp / 100;
  const hi = data.policy_max_bp / 100;
  return (
    <Card withBorder padding="sm">
      <Text fw={600} size="sm" mb={4}>
        Pay policy
      </Text>
      <Text size="sm" c="dimmed" mb="xs" data-testid="pay-policy">
        Now: {data.policy_mode} ({pct(data.policy_pct_bp)} of each member&apos;s market rate)
      </Text>
      <Group align="flex-end">
        <SegmentedControl
          value={mode}
          onChange={(v) => {
            setMode(v);
            if (v === 'match') setPercent(100);
          }}
          data={['match', 'lag', 'lead']}
          aria-label="Pay policy"
        />
        <NumberInput
          label="Share of market (%)"
          value={percent}
          onChange={(v) => setPercent(Number(v))}
          min={lo}
          max={hi}
          disabled={mode === 'match'}
          w={160}
        />
        <Button
          onClick={() =>
            run({
              kind: 'set_pay_policy',
              mode: mode as 'match' | 'lag' | 'lead',
              pct_bp: Math.round(percent * 100),
            })
          }
          loading={act.isPending}
          data-testid="set-pay-policy"
        >
          Set policy
        </Button>
      </Group>
      <ErrorLine error={act.error} />
    </Card>
  );
}

function OpenSearch({ slug, data }: { slug: string; data: RecruitmentData }) {
  const people = usePeople(slug);
  const { run, act } = useAction(slug);
  const [region, setRegion] = useState<string | null>(
    data.regions.find((r) => r.is_home)?.zone ?? null,
  );
  const [role, setRole] = useState<string | null>(data.roles[0]?.key ?? null);
  const [channel, setChannel] = useState<string | null>(data.channels[0]?.key ?? null);
  const [sponsor, setSponsor] = useState<string | null>(null);
  const needed = data.channels.find((c) => c.key === channel)?.role ?? null;
  const sponsors = (people.data ?? []).filter((m) => needed === null || m.role === needed);
  return (
    <Card withBorder padding="sm">
      <Text fw={600} size="sm" mb="xs">
        Open a search
      </Text>
      <Group align="flex-end">
        <Select
          label="Region"
          data={data.regions.map((r) => ({ value: r.zone, label: r.label }))}
          value={region}
          onChange={setRegion}
          w={200}
        />
        <Select
          label="Role"
          data={data.roles.map((r) => ({ value: r.key, label: r.label }))}
          value={role}
          onChange={setRole}
          w={180}
        />
        <Select
          label="Channel"
          data={data.channels.map((c) => ({ value: c.key, label: c.label }))}
          value={channel}
          onChange={setChannel}
          w={140}
        />
        <Select
          label="Sponsor"
          placeholder="Who vouches"
          data={sponsors.map((m) => ({
            value: String(m.id),
            label: `${m.first_name} ${m.last_name} (${m.role_label})`,
          }))}
          value={sponsor}
          onChange={setSponsor}
          w={260}
        />
        <Button
          disabled={!region || !role || !channel || !sponsor}
          loading={act.isPending}
          onClick={() =>
            run({
              kind: 'open_search',
              region: region ?? '',
              role: role ?? '',
              channel: channel ?? '',
              sponsor_id: Number(sponsor),
            })
          }
          data-testid="open-search"
        >
          Open search
        </Button>
      </Group>
      <Text size="xs" c="dimmed" mt={4}>
        Recruits arrive each month while the search is open. The sponsor&apos;s judgement of talent
        sets how much is known of them.
      </Text>
      <ErrorLine error={act.error} />
    </Card>
  );
}

const poolHelper = createColumnHelper<GameTableFeatures, Pool>();
const recruitHelper = createColumnHelper<GameTableFeatures, Recruit>();
const offerHelper = createColumnHelper<GameTableFeatures, Offer>();

function poolColumns(close: (id: number) => void) {
  return poolHelper.columns([
    poolHelper.accessor('region_label', { header: 'Region', sortFn: 'alphanumeric' }),
    poolHelper.accessor('role_label', { header: 'Role', sortFn: 'alphanumeric' }),
    poolHelper.accessor('channel', { header: 'Channel', sortFn: 'alphanumeric' }),
    poolHelper.accessor('sponsor_name', { header: 'Sponsor', sortFn: 'alphanumeric' }),
    poolHelper.accessor('opened_label', { header: 'Opened', sortFn: 'alphanumeric' }),
    poolHelper.accessor('open_recruits', {
      header: 'Recruits',
      sortFn: 'basic',
      cell: (c) => <span className="tst-num">{c.getValue()}</span>,
    }),
    poolHelper.accessor('status', {
      header: 'Status',
      sortFn: 'alphanumeric',
      cell: (c) =>
        c.getValue() === 'open' ? (
          <Group gap={6}>
            <Badge variant="light">open</Badge>
            <Button size="compact-xs" variant="subtle" onClick={() => close(c.row.original.id)}>
              Close
            </Button>
          </Group>
        ) : (
          <Badge variant="outline" color="gray">
            closed
          </Badge>
        ),
    }),
  ]);
}

function recruitColumns(select: (id: number) => void) {
  return recruitHelper.columns([
    recruitHelper.accessor((r) => `${r.last_name}, ${r.first_name}`, {
      id: 'name',
      header: 'Name',
      sortFn: 'alphanumeric',
      cell: (c) => (
        <Button
          size="compact-sm"
          variant="subtle"
          onClick={() => select(c.row.original.id)}
          data-testid="recruit-link"
        >
          {c.row.original.first_name} {c.row.original.last_name}
        </Button>
      ),
    }),
    recruitHelper.accessor('role_label', { header: 'Role', sortFn: 'alphanumeric' }),
    recruitHelper.accessor('rank_label', { header: 'Rank', sortFn: 'alphanumeric' }),
    recruitHelper.accessor('age', { header: 'Age', sortFn: 'basic' }),
    recruitHelper.accessor('region_label', { header: 'Region', sortFn: 'alphanumeric' }),
    recruitHelper.accessor('sponsor_name', { header: 'Sponsor', sortFn: 'alphanumeric' }),
    recruitHelper.accessor('rating', {
      header: 'Rating',
      sortFn: 'basic',
      cell: (c) => <span className="tst-num">{c.getValue().toFixed(1)}</span>,
    }),
    recruitHelper.accessor('potential', { header: 'Potential', sortFn: 'alphanumeric' }),
    recruitHelper.accessor('ask_monthly_cents', {
      header: 'Asks a month',
      sortFn: 'basic',
      cell: (c) => <span className="tst-num">{formatMoney(c.getValue())}</span>,
    }),
    recruitHelper.accessor('met', {
      header: 'Met',
      sortFn: 'basic',
      cell: (c) => (c.getValue() ? 'yes' : '—'),
    }),
    recruitHelper.accessor('expires_label', { header: 'Leaves', sortFn: 'alphanumeric' }),
  ]);
}

const offerColumns = offerHelper.columns([
  offerHelper.accessor('candidate_name', { header: 'Recruit', sortFn: 'alphanumeric' }),
  offerHelper.accessor('monthly_cents', {
    header: 'Pay a month',
    sortFn: 'basic',
    cell: (c) => <span className="tst-num">{formatMoney(c.getValue())}</span>,
  }),
  offerHelper.accessor('made_label', { header: 'Made', sortFn: 'alphanumeric' }),
  offerHelper.accessor('status', {
    header: 'Status',
    sortFn: 'alphanumeric',
    cell: (c) => <span data-testid="offer-status">{c.getValue()}</span>,
  }),
]);

function RecruitPanel({ slug, recruit }: { slug: string; recruit: Recruit }) {
  const { run, act } = useAction(slug);
  const [dollars, setDollars] = useState<number>(recruit.ask_monthly_cents / 100);
  const cents = Math.round(dollars * 100);
  const hint = useOfferHint(slug, recruit.met ? recruit.id : 0, cents);
  return (
    <Card withBorder padding="sm" data-testid="recruit-panel">
      <Group justify="space-between">
        <div>
          <Text fw={600} data-testid="recruit-name">
            {recruit.first_name} {recruit.last_name}
          </Text>
          <Text size="sm" c="dimmed">
            {recruit.role_label} · {recruit.rank_label} · age {recruit.age} · {recruit.region_label}{' '}
            · vouched for by {recruit.sponsor_name}
          </Text>
        </div>
        <Text size="sm">
          Potential: <b>{recruit.potential}</b>
        </Text>
      </Group>
      <SimpleGrid cols={{ base: 1, sm: 2 }} mt="xs">
        {[
          { title: 'Skills', rows: recruit.skills },
          { title: 'Personality', rows: recruit.personality },
        ].map((g) => (
          <Table key={g.title} withRowBorders={false} verticalSpacing={1} aria-label={g.title}>
            <Table.Tbody>
              {g.rows.map((r) => (
                <Table.Tr key={r.key}>
                  <Table.Td>{r.label}</Table.Td>
                  <Table.Td ta="right">
                    <AttributeRange range={r} label={r.label} />
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        ))}
      </SimpleGrid>
      <Group mt="sm" align="flex-end">
        <Button
          variant="light"
          onClick={() => run({ kind: 'meet', candidate_id: recruit.id })}
          data-testid="meet"
        >
          {recruit.met ? 'Meet again' : 'Meet'}
        </Button>
        <Button variant="light" onClick={() => run({ kind: 'check', candidate_id: recruit.id })}>
          Ask around
        </Button>
        <NumberInput
          label="Offer a month ($)"
          value={dollars}
          onChange={(v) => setDollars(Number(v))}
          min={1}
          w={160}
          data-testid="offer-amount"
        />
        <Button
          disabled={!recruit.met || recruit.pending_offer_id !== null}
          onClick={() =>
            run({ kind: 'make_offer', candidate_id: recruit.id, monthly_cents: cents })
          }
          loading={act.isPending}
          data-testid="make-offer"
        >
          Make offer
        </Button>
        {recruit.pending_offer_id !== null && (
          <Button
            variant="subtle"
            color="red"
            onClick={() => run({ kind: 'withdraw_offer', offer_id: recruit.pending_offer_id ?? 0 })}
          >
            Withdraw offer
          </Button>
        )}
      </Group>
      <Text size="sm" mt={4} data-testid="offer-hint">
        {!recruit.met
          ? 'Meet the recruit before making an offer.'
          : recruit.pending_offer_id !== null
            ? 'An offer is pending: the answer comes next month.'
            : hint.data
              ? `Likely response: ${hint.data.hint}. Asks ${formatMoney(hint.data.ask_monthly_cents)} a month; below ${formatMoney(hint.data.floor_monthly_cents)} they always decline.`
              : ''}
      </Text>
      <ErrorLine error={act.error} />
    </Card>
  );
}

export function RecruitmentScreen() {
  const { slug = '' } = useParams();
  const rec = useRecruitment(slug);
  const { run } = useAction(slug);
  const [selected, setSelected] = useState<number | null>(null);
  const pools = useTable({
    features: gameTableFeatures,
    columns: poolColumns((id) => run({ kind: 'close_search', search_id: id })),
    data: rec.data?.pools ?? [],
  });
  const recruits = useTable({
    features: gameTableFeatures,
    columns: recruitColumns(setSelected),
    data: rec.data?.recruits ?? [],
  });
  const offers = useTable({
    features: gameTableFeatures,
    columns: offerColumns,
    data: rec.data?.offers ?? [],
  });
  if (rec.isPending) return <Loading />;
  if (!rec.data) return <LoadError title="Recruitment" error={rec.error} />;
  const data = rec.data;
  const chosen = data.recruits.find((r) => r.id === selected) ?? null;
  return (
    <Stack gap="md">
      <AreaOwner slug={slug} area="recruitment" /> {/* PL-M17 */}
      <Title order={2}>Recruitment</Title>
      <SimpleGrid cols={{ base: 1, lg: 2 }}>
        <PayPolicy slug={slug} data={data} />
        <Card withBorder padding="sm">
          <Text fw={600} size="sm" mb={4}>
            Regions
          </Text>
          <Table withRowBorders={false} verticalSpacing={2} aria-label="Regions">
            <Table.Tbody>
              {data.regions.map((r) => (
                <Table.Tr key={r.zone} data-testid="region-row">
                  <Table.Td>
                    {r.label} {r.is_home && <Badge size="xs">home</Badge>}
                  </Table.Td>
                  <Table.Td ta="right" className="tst-num">
                    pay {pct(r.pay_index_bp)}
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Card>
      </SimpleGrid>
      <OpenSearch slug={slug} data={data} />
      <Text fw={600}>Searches</Text>
      <DataTable table={pools} label="Searches" rowTestId="pool-row" empty="No searches yet." />
      <Text fw={600}>Recruits</Text>
      <DataTable
        table={recruits}
        label="Recruits"
        rowTestId="recruit-row"
        empty="No recruits in the pools. Open a search and press Continue."
      />
      {chosen && <RecruitPanel key={chosen.id} slug={slug} recruit={chosen} />}
      <Text fw={600}>Offers</Text>
      <DataTable table={offers} label="Offers" rowTestId="offer-row" empty="No offers made." />
      <Card withBorder padding="sm">
        <Text fw={600} size="sm" mb={4}>
          Latest
        </Text>
        {data.recent.length === 0 ? (
          <Text size="sm" c="dimmed">
            Nothing yet.
          </Text>
        ) : (
          data.recent.map((e, n) => (
            <Text key={n} size="sm" data-testid="recent-line">
              <span className="tst-num">{e.date_label}</span> {e.text}
            </Text>
          ))
        )}
      </Card>
    </Stack>
  );
}
