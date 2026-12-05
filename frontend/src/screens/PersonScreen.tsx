import {
  Alert,
  Anchor,
  Badge,
  Button,
  Card,
  Group,
  Select,
  SimpleGrid,
  Stack,
  Table,
  Text,
  Title,
} from '@mantine/core';
import { useState } from 'react';
import { Link, useParams } from 'react-router';
import { HeatBand, HeatExplainDrawer } from '../components/HeatExplain';
import { StrainMeter } from '../components/StrainMeter';
import { AttributeRange } from '../core/components/AttributeRange';
import { LoadError, Loading } from '../core/components/ScreenState';
import { byStrength } from '../core/lib/attr';
import { formatMoney } from '../core/lib/format';
import {
  useAct,
  useCouncil,
  usePerson,
  useRecruitment,
  type AttrRange,
  type MemberSummary,
} from '../lib/api';
import { confidenceText } from '../lib/council';
import { trendLabel } from '../lib/heat';

// Person (spec 17; PL-M1a): one member as the organisation knows them. Attributes are
// revealed ranges; potential is a phrase. Nothing hidden reaches this screen (SC-0008). From
// PL-M1b: pay, morale as a band, region, sponsor, and the promote and change-role actions.

const GROUPS: readonly { key: string; label: string }[] = [
  { key: 'operations', label: 'Operations' },
  { key: 'discretion', label: 'Discretion' },
  { key: 'leadership', label: 'Leadership' },
  { key: 'personality', label: 'Personality' },
];

function AttrTable({ title, rows }: { title: string; rows: readonly AttrRange[] }) {
  return (
    <Card withBorder padding="sm">
      <Text fw={600} size="sm" mb={4}>
        {title}
      </Text>
      <Table withRowBorders={false} verticalSpacing={2} aria-label={title}>
        <Table.Tbody>
          {rows.map((r) => (
            <Table.Tr key={r.key} data-testid={`attr-${r.key}`}>
              <Table.Td>{r.label}</Table.Td>
              <Table.Td ta="right">
                <AttributeRange range={r} label={r.label} />
              </Table.Td>
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </Card>
  );
}

/** Promote and change role (PL-M1b): immediate actions; the server checks every rule. */
function MemberActions({ slug, member }: { slug: string; member: MemberSummary }) {
  const act = useAct(slug);
  const rec = useRecruitment(slug);
  const [role, setRole] = useState<string | null>(null);
  const roles = (rec.data?.member_roles ?? []).filter((r) => r.key !== member.role);
  return (
    <Card withBorder padding="sm">
      <Text fw={600} size="sm" mb={4}>
        Rank and role
      </Text>
      <Group align="flex-end">
        <Button
          variant="light"
          onClick={() => act.mutate({ kind: 'promote', person_id: member.id })}
          loading={act.isPending}
          data-testid="promote"
        >
          Promote
        </Button>
        <Select
          label="New role"
          data={roles.map((r) => ({ value: r.key, label: r.label }))}
          value={role}
          onChange={setRole}
          w={200}
          data-testid="role-select"
        />
        <Button
          variant="light"
          disabled={!role}
          onClick={() =>
            act.mutate({ kind: 'change_role', person_id: member.id, role: role ?? '' })
          }
        >
          Change role
        </Button>
      </Group>
      <Text size="xs" c="dimmed" mt={4}>
        Pay follows the pay policy for the new rank or role at once.
      </Text>
      {act.error && (
        <Alert color="red" variant="light" mt="xs" data-testid="action-error">
          {act.error.message}
        </Alert>
      )}
    </Card>
  );
}

export function PersonScreen() {
  const { slug = '', personId = '' } = useParams();
  const person = usePerson(slug, Number(personId));
  const council = useCouncil(slug); // PL-M6: the plaza they hold, if any
  const [heatOpen, setHeatOpen] = useState(false); // PL-M5a
  if (person.isPending) return <Loading />;
  if (!person.data) return <LoadError title="Person" error={person.error} />;
  const p = person.data;
  const s = p.summary;
  const all = [...p.skills, ...p.personality];
  const top = [...p.skills].sort(byStrength).slice(0, 3);
  const holds = council.data?.members.find((m) => m.person_id === Number(personId));
  return (
    <Stack gap="md">
      <Anchor component={Link} to={`/game/${slug}/people`} size="sm">
        ← People
      </Anchor>
      <Group justify="space-between" align="flex-start">
        <div>
          <Title order={2} data-testid="person-name">
            {s.first_name} {s.last_name}
          </Title>
          <Text c="dimmed">
            {s.role_label} · {s.rank_label} · age {s.age} · since {s.start_date_label}
          </Text>
        </div>
        <Group>
          {s.is_leader && <Badge>Leader</Badge>}
          <StrainMeter strain={s.strain} burntOut={s.burnt_out} />
        </Group>
      </Group>
      <Group gap="xl">
        <Text size="sm">
          Potential: <b data-testid="potential">{p.potential}</b>
        </Text>
        <Text size="sm">Rating: {s.rating.toFixed(1)}</Text>
        <Text size="sm">Strongest: {top.map((r) => r.label).join(', ')}</Text>
        {p.heat_band && (
          <Group gap={6} data-testid="person-heat">
            <Text size="sm">Heat:</Text>
            <HeatBand band={p.heat_band} testId="person-heat-band" />
            <Text size="sm">{trendLabel(p.heat_trend)}</Text>
            <Button
              size="compact-xs"
              variant="subtle"
              data-testid="person-heat-explain"
              onClick={() => setHeatOpen(true)}
            >
              Explain
            </Button>
          </Group>
        )}
      </Group>
      {heatOpen && (
        <HeatExplainDrawer
          slug={slug}
          target={{ kind: 'person', id: s.id }}
          title={`Heat: ${s.first_name} ${s.last_name}`}
          onClose={() => setHeatOpen(false)}
        />
      )}
      {!s.is_leader && (
        <Group gap="xl">
          <Text size="sm">
            Pay: <b data-testid="pay">{formatMoney(s.pay_monthly_cents)}</b> a month
          </Text>
          <Text size="sm">
            Morale: <b data-testid="morale">{s.morale_band ?? '—'}</b>
          </Text>
          <Text size="sm">Region: {s.region_label}</Text>
          <Text size="sm" data-testid="sponsor">
            Sponsor: {s.sponsor_name ?? 'none (a founding member of the crew)'}
          </Text>
          <Text size="sm" data-testid="rank">
            Rank: {s.rank_label}
          </Text>
        </Group>
      )}
      {holds && (
        <Text size="sm" data-testid="person-holds">
          Holds <Link to={`/game/${slug}/territory`}>{holds.plaza_name}</Link>
          {holds.confidence !== null && `, confidence ${confidenceText(holds.confidence)}`}
          {holds.seated ? ' · a council seat' : ' · no council seat'} (
          <Link to={`/game/${slug}/council`}>Council</Link>)
        </Text>
      )}
      <SimpleGrid cols={{ base: 1, sm: 2, lg: 4 }}>
        {GROUPS.map((g) => (
          <AttrTable key={g.key} title={g.label} rows={all.filter((r) => r.group === g.key)} />
        ))}
      </SimpleGrid>
      {!s.is_leader && <MemberActions slug={slug} member={s} />}
      <Card withBorder padding="sm">
        <Text fw={600} size="sm" mb={4}>
          Profile
        </Text>
        {p.work_style ? (
          <Text size="sm">
            Work style: {p.work_style}. Interests: {p.interests.join(', ')}.
          </Text>
        ) : (
          <Text size="sm" c="dimmed" data-testid="profile-unknown">
            Not yet known.
          </Text>
        )}
        {p.revealed_tags.length > 0 && (
          <Group gap={4} mt={4}>
            {p.revealed_tags.map((t) => (
              <Badge key={t} variant="light">
                {t}
              </Badge>
            ))}
          </Group>
        )}
      </Card>
    </Stack>
  );
}
