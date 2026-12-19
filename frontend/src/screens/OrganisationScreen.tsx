// Organisation (spec 17; PL-M2): the cell diagram, the selected unit's members and actions,
// new units, and the leadership panel (the four seats). Every number comes from the API;
// this screen formats it and sends the player's actions (TST ADR-0014). Seats show fit bands
// only: no score, effect or mistake reaches the front end (SC-0008).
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
  Switch,
  Text,
  TextInput,
  Title,
} from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState, type KeyboardEvent } from 'react';
import { Link, useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { LoadError, Loading } from '../core/components/ScreenState';
import {
  useOrgAction,
  useOrganisation,
  useSeats,
  type OrgActionBody,
  type OrgUnit,
  type Organisation,
  type Placement,
  type Seat,
} from '../lib/api';
import { layoutTree, percent } from '../lib/orgTree';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';
import { AreaOwner } from '../components/AreaOwner';

const BOX_W = 196;
const BOX_H = 78;
const GAP_X = 18;
const GAP_Y = 34;
const PAD = 8;
const ROOT = 'root';
const FIT_COLOUR: Readonly<Record<string, string>> = {
  weak: 'red',
  fair: 'yellow',
  good: 'teal',
  strong: 'green',
  unknown: 'gray',
};

type Act = (body: OrgActionBody) => void;

function nameOf(org: Organisation, id: number | null | undefined): string {
  if (id === null || id === undefined) return 'no leader';
  return org.people.find((p) => p.person_id === id)?.name ?? `#${id}`;
}

// --- the cell diagram ------------------------------------------------------------------------

function CellDiagram({
  org,
  selected,
  onSelect,
}: {
  org: Organisation;
  selected: number | null;
  onSelect: (id: number | null) => void;
}) {
  const placed = useMemo(() => layoutTree(org.units), [org.units]);
  const at = new Map(placed.map((p) => [p.id, p]));
  const units = new Map(org.units.map((u) => [u.id, u]));
  const leaders = new Map(org.leaders.map((l) => [l.person_id, l]));
  const columns = Math.max(...placed.map((p) => p.x)) + 1;
  const depth = Math.max(...placed.map((p) => p.depth)) + 1;
  const width = columns * (BOX_W + GAP_X);
  const height = depth * (BOX_H + GAP_Y);
  const left = (x: number) => x * (BOX_W + GAP_X) + GAP_X / 2;
  const top = (d: number) => d * (BOX_H + GAP_Y) + PAD;
  const keys = (id: number | null) => (e: KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      onSelect(id);
    }
  };
  return (
    <svg
      width={width}
      height={height}
      role="group"
      aria-label="Cell diagram"
      data-testid="cell-diagram"
      style={{ maxWidth: '100%', height: 'auto' }}
      viewBox={`0 0 ${width} ${height}`}
    >
      {org.units.map((u) => {
        const me = at.get(u.id);
        const parent = at.get(u.parent_id !== null && units.has(u.parent_id) ? u.parent_id : null);
        if (!me || !parent) return null;
        return (
          <line
            key={`l${u.id}`}
            x1={left(parent.x) + BOX_W / 2}
            y1={top(parent.depth) + BOX_H}
            x2={left(me.x) + BOX_W / 2}
            y2={top(me.depth)}
            stroke="var(--tst-border)"
          />
        );
      })}
      {placed.map((p) => {
        const unit = p.id === null ? null : (units.get(p.id) ?? null);
        const leaderId = unit ? unit.leader_id : org.leader_id;
        const span = leaderId !== null ? leaders.get(leaderId) : undefined;
        const isSel = p.id === selected;
        const x = left(p.x);
        const y = top(p.depth);
        const title = unit ? unit.name : 'The leader';
        const kind = unit
          ? `${unit.kind_label}${unit.level ? ` · ${unit.level}` : ''}`
          : 'Top of the organisation';
        const headcount = unit
          ? unit.member_ids.length
          : org.people.filter((m) => m.unit_id === null).length;
        return (
          <g
            key={p.id ?? ROOT}
            tabIndex={0}
            role="button"
            aria-pressed={isSel}
            aria-label={`${title}: ${kind}`}
            data-testid="org-box"
            data-unit={p.id ?? ROOT}
            onClick={() => onSelect(p.id)}
            onKeyDown={keys(p.id)}
            style={{ cursor: 'pointer' }}
          >
            <rect
              x={x}
              y={y}
              width={BOX_W}
              height={BOX_H}
              rx={4}
              fill="var(--tst-panel)"
              stroke={isSel ? 'var(--tst-accent)' : 'var(--tst-border)'}
              strokeWidth={isSel ? 2 : 1}
            />
            <text x={x + PAD} y={y + 16} fontSize={12} fontWeight={600} fill="var(--tst-text)">
              {title}
            </text>
            <text x={x + PAD} y={y + 31} fontSize={10} fill="var(--tst-muted)">
              {kind}
            </text>
            <text x={x + PAD} y={y + 46} fontSize={10} fill="var(--tst-text)">
              {nameOf(org, leaderId)} · {headcount} {headcount === 1 ? 'member' : 'members'}
            </text>
            <text
              x={x + PAD}
              y={y + 61}
              fontSize={10}
              fill={span?.over_span ? 'var(--tst-warn)' : 'var(--tst-muted)'}
            >
              {span ? `span ${span.reports} of ${span.span_limit}` : 'no reports'}
              {span?.manager_label ? ` · ${span.manager_label}` : ''}
            </text>
            {unit?.exposure_bp !== null && unit?.exposure_bp !== undefined && (
              <text x={x + PAD} y={y + 74} fontSize={10} fill="var(--tst-muted)">
                exposure {percent(unit.exposure_bp)} · overhead {percent(unit.overhead_bp)}
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
}

// --- the selected unit -------------------------------------------------------------------

const helper = createColumnHelper<GameTableFeatures, Placement>();

function memberColumns(slug: string) {
  return helper.columns([
    helper.accessor('name', {
      header: 'Name',
      sortFn: 'alphanumeric',
      cell: (c) => (
        <Link to={`/game/${slug}/people/${c.row.original.person_id}`}>{c.getValue()}</Link>
      ),
    }),
    helper.accessor('role_label', { header: 'Role', sortFn: 'alphanumeric' }),
    helper.accessor('rank_label', { header: 'Rank', sortFn: 'alphanumeric' }),
    helper.accessor('exposure_bp', {
      header: 'Exposure',
      sortFn: 'basic',
      cell: (c) => <span className="tst-num">{percent(c.getValue())}</span>,
    }),
    helper.accessor('overhead_bp', {
      header: 'Overhead',
      sortFn: 'basic',
      cell: (c) => <span className="tst-num">{percent(c.getValue())}</span>,
    }),
  ]);
}

function unitOptions(org: Organisation) {
  return [
    { value: ROOT, label: 'Reports to the leader' },
    ...org.units.map((u) => ({ value: String(u.id), label: `${u.kind_label}: ${u.name}` })),
  ];
}

function UnitPanel({
  slug,
  org,
  unit,
  act,
  busy,
}: {
  slug: string;
  org: Organisation;
  unit: OrgUnit | null;
  act: Act;
  busy: boolean;
}) {
  const members = org.people.filter(
    (p) => p.unit_id === (unit?.id ?? null) && p.person_id !== org.leader_id,
  );
  const table = useTable({
    features: gameTableFeatures,
    columns: memberColumns(slug),
    data: members,
  });
  const [name, setName] = useState('');
  const [leader, setLeader] = useState<string | null>(null);
  const [mover, setMover] = useState<string | null>(null);
  const [dest, setDest] = useState<string | null>(null);
  const others = org.people.filter((p) => p.person_id !== org.leader_id);
  return (
    <Stack gap="xs">
      <Title order={4} data-testid="unit-panel-title">
        {unit ? `${unit.kind_label}: ${unit.name}` : 'Reporting to the leader'}
      </Title>
      <DataTable
        table={table}
        label="Unit members"
        rowTestId="unit-member-row"
        empty="No members."
      />
      {unit && (
        <>
          <Group align="flex-end" gap="xs">
            <Select
              label="Leader"
              data-testid="leader-select"
              data={members.map((m) => ({ value: String(m.person_id), label: m.name }))}
              value={leader}
              onChange={setLeader}
              placeholder={nameOf(org, unit.leader_id)}
              w={180}
            />
            <Button
              size="xs"
              disabled={busy || leader === null}
              onClick={() =>
                act({ kind: 'set_unit_leader', unit_id: unit.id, person_id: Number(leader) })
              }
            >
              Set leader
            </Button>
            {unit.leader_id !== null && (
              <Button
                size="xs"
                variant="default"
                disabled={busy}
                onClick={() => act({ kind: 'set_unit_leader', unit_id: unit.id, person_id: null })}
              >
                Remove leader
              </Button>
            )}
          </Group>
          {unit.level !== null && (
            <Stack gap={4}>
              <Text size="sm">Compartment level</Text>
              <SegmentedControl
                data-testid="level-control"
                value={unit.level}
                disabled={busy}
                data={org.levels.map((l) => ({ value: l.key, label: l.label }))}
                onChange={(level) => act({ kind: 'set_compartment', unit_id: unit.id, level })}
              />
              <Text size="xs" c="dimmed">
                {org.levels.find((l) => l.key === unit.level)?.summary}
              </Text>
            </Stack>
          )}
          <Group align="flex-end" gap="xs">
            <TextInput
              label="Rename"
              value={name}
              onChange={(e) => setName(e.currentTarget.value)}
              w={180}
            />
            <Button
              size="xs"
              disabled={busy || !name.trim()}
              onClick={() => act({ kind: 'rename_unit', unit_id: unit.id, name })}
            >
              Rename
            </Button>
            <Button
              size="xs"
              color="red"
              variant="light"
              disabled={busy}
              onClick={() => act({ kind: 'dissolve_unit', unit_id: unit.id })}
              data-testid="dissolve"
            >
              Dissolve
            </Button>
          </Group>
        </>
      )}
      <Group align="flex-end" gap="xs">
        <Select
          label="Move member"
          data-testid="move-member"
          searchable
          data={others.map((m) => ({ value: String(m.person_id), label: m.name }))}
          value={mover}
          onChange={setMover}
          w={180}
        />
        <Select
          label="To"
          data-testid="move-to"
          data={unitOptions(org)}
          value={dest ?? (unit ? String(unit.id) : ROOT)}
          onChange={setDest}
          w={200}
        />
        <Button
          size="xs"
          data-testid="move-submit"
          disabled={busy || mover === null}
          onClick={() => {
            const target = dest ?? (unit ? String(unit.id) : ROOT);
            act({
              kind: 'move_member',
              person_id: Number(mover),
              unit_id: target === ROOT ? null : Number(target),
            });
          }}
        >
          Move
        </Button>
      </Group>
    </Stack>
  );
}

// --- new units -------------------------------------------------------------------------------

function CreateUnit({ org, act, busy }: { org: Organisation; act: Act; busy: boolean }) {
  const [kind, setKind] = useState<string | null>('crew');
  const [name, setName] = useState('');
  const [parent, setParent] = useState<string | null>(ROOT);
  const [zone, setZone] = useState<string | null>(null);
  const chosen = org.kinds.find((k) => k.key === kind);
  const parents = chosen
    ? [
        ...(chosen.parents.includes(ROOT) ? [{ value: ROOT, label: 'Top level' }] : []),
        ...org.units
          .filter((u) => chosen.parents.includes(u.kind))
          .map((u) => ({ value: String(u.id), label: `${u.kind_label}: ${u.name}` })),
      ]
    : [];
  return (
    <Card withBorder>
      <Title order={4} mb="xs">
        New unit
      </Title>
      {!org.cells_unlocked && (
        <Text size="xs" c="dimmed" mb="xs" data-testid="cells-locked">
          Cells and regions open at {org.cells_unlock_members} members ({org.members} now).
        </Text>
      )}
      <Group align="flex-end" gap="xs">
        <Select
          label="Kind"
          data-testid="create-kind"
          data={org.kinds.map((k) => ({ value: k.key, label: k.label, disabled: !k.open }))}
          value={kind}
          onChange={(v) => {
            setKind(v);
            setParent(ROOT);
          }}
          w={130}
        />
        <TextInput
          label="Name"
          value={name}
          onChange={(e) => setName(e.currentTarget.value)}
          w={180}
        />
        <Select label="Under" data={parents} value={parent} onChange={setParent} w={200} />
        {chosen?.key === 'region' && (
          <Select
            label="Zone"
            data={org.zones.map((z) => ({ value: z.key, label: z.label }))}
            value={zone}
            onChange={setZone}
            w={200}
          />
        )}
        <Button
          data-testid="create-submit"
          disabled={busy || !kind || !name.trim()}
          onClick={() =>
            act({
              kind: 'create_unit',
              unit_kind: kind ?? 'crew',
              name,
              parent_id: parent === ROOT || parent === null ? null : Number(parent),
              zone: chosen?.key === 'region' ? zone : null,
            })
          }
        >
          Create
        </Button>
      </Group>
      {chosen && (
        <Text size="xs" c="dimmed" mt={4}>
          {chosen.summary}
        </Text>
      )}
    </Card>
  );
}

// --- recruitment plans (sub-task 9) ---------------------------------------------------------

function Plans({ org, act, busy }: { org: Organisation; act: Act; busy: boolean }) {
  const [owner, setOwner] = useState<string | null>(null);
  const [role, setRole] = useState<string | null>(null);
  const [target, setTarget] = useState<number>(2);
  const [ratio, setRatio] = useState<number>(100);
  const [channel, setChannel] = useState<string | null>('vouched');
  const units = new Map(org.units.map((u) => [u.id, u]));
  return (
    <Card withBorder data-testid="plans">
      <Title order={4} mb="xs">
        Recruitment plans
      </Title>
      <Text size="xs" c="dimmed" mb="xs">
        A crew or cell leader, or the second-in-command, works a plan each month: opens a search in
        the unit&apos;s region, meets the best recruits and makes offers. Hires join the unit.
      </Text>
      {org.plans.length === 0 ? (
        <Text size="sm" c="dimmed">
          No plans.
        </Text>
      ) : (
        <Stack gap={4}>
          {org.plans.map((p) => (
            <Group key={p.id} justify="space-between" data-testid="plan-row">
              <Text size="sm">
                {p.owner_name}: {p.hired} of {p.target} {p.role_label.toLowerCase()}
                {p.unit_id !== null ? ` for ${units.get(p.unit_id)?.name ?? 'a unit'}` : ''} ·{' '}
                {p.status}
                {p.last_activity ? ` · last month ${p.last_activity}` : ''}
              </Text>
              <Button
                size="xs"
                variant="default"
                disabled={busy}
                onClick={() => act({ kind: 'close_plan', plan_id: p.id })}
              >
                Close
              </Button>
            </Group>
          ))}
        </Stack>
      )}
      <Group align="flex-end" gap="xs" mt="sm">
        <Select
          label="Delegate"
          data-testid="plan-owner"
          data={org.plan_owners.map((id) => ({ value: String(id), label: nameOf(org, id) }))}
          value={owner}
          onChange={setOwner}
          placeholder={org.plan_owners.length ? undefined : 'No leaders yet'}
          w={180}
        />
        <Select
          label="Role"
          data-testid="plan-role"
          data={org.plan_roles.map((r) => ({ value: r.key, label: r.label }))}
          value={role}
          onChange={setRole}
          w={170}
        />
        <NumberInput
          label="Recruits"
          min={1}
          value={target}
          onChange={(v) => setTarget(Number(v))}
          w={90}
        />
        <NumberInput
          label="Offer (% of ask)"
          min={1}
          value={ratio}
          onChange={(v) => setRatio(Number(v))}
          w={130}
        />
        <Select label="Channel" data={org.channels} value={channel} onChange={setChannel} w={120} />
        <Button
          data-testid="plan-submit"
          disabled={busy || owner === null || role === null}
          onClick={() =>
            act({
              kind: 'open_plan',
              owner_id: Number(owner),
              role: role ?? '',
              target,
              ratio_bp: ratio * 100,
              channel: channel ?? 'vouched',
            })
          }
        >
          Open plan
        </Button>
      </Group>
    </Card>
  );
}

// --- the leadership panel ----------------------------------------------------------------

function SeatCard({ seat, act, busy }: { seat: Seat; act: Act; busy: boolean }) {
  const [pick, setPick] = useState<string | null>(null);
  const [enabled, setEnabled] = useState(seat.enabled);
  const [rails, setRails] = useState<Record<string, number>>(
    Object.fromEntries(seat.guardrails.map((g) => [g.key, g.value])),
  );
  return (
    <Card withBorder data-testid={`seat-${seat.key}`}>
      <Group justify="space-between">
        <Text fw={600}>{seat.label}</Text>
        {seat.holder ? (
          <Badge color={FIT_COLOUR[seat.holder.fit]} data-testid="seat-fit">
            {seat.holder.fit}
          </Badge>
        ) : (
          <Badge color="gray">vacant</Badge>
        )}
      </Group>
      <Text size="sm" data-testid="seat-holder">
        {seat.holder ? `${seat.holder.name} (${seat.holder.rank_label})` : 'Vacant'}
      </Text>
      <Text size="xs" c="dimmed" mt={4}>
        {seat.effect}
      </Text>
      {seat.holder ? (
        <Button
          size="xs"
          variant="default"
          mt="xs"
          disabled={busy}
          onClick={() => act({ kind: 'vacate_seat', seat: seat.key })}
        >
          Vacate
        </Button>
      ) : (
        <Group align="flex-end" gap="xs" mt="xs">
          <Select
            label="Appoint"
            data-testid={`appoint-${seat.key}`}
            data={seat.candidates.map((c) => ({
              value: String(c.person_id),
              label: `${c.name} (${c.fit})`,
            }))}
            value={pick}
            onChange={setPick}
            w={210}
          />
          <Button
            size="xs"
            disabled={busy || pick === null}
            onClick={() => act({ kind: 'appoint_seat', seat: seat.key, person_id: Number(pick) })}
          >
            Appoint
          </Button>
        </Group>
      )}
      {seat.does ? (
        <Stack gap={4} mt="sm">
          <Text size="xs">Under authority: {seat.does}</Text>
          <Switch
            label="Authority given"
            checked={enabled}
            onChange={(e) => setEnabled(e.currentTarget.checked)}
            data-testid={`authority-${seat.key}`}
          />
          {seat.guardrails.map((g) => (
            <NumberInput
              key={g.key}
              label={g.label}
              min={g.min}
              max={g.max}
              value={rails[g.key]}
              onChange={(v) => setRails({ ...rails, [g.key]: Number(v) })}
              size="xs"
              w={240}
            />
          ))}
          <Button
            size="xs"
            w={140}
            disabled={busy}
            data-testid={`authority-save-${seat.key}`}
            onClick={() =>
              act({
                kind: 'set_authority',
                seat: seat.key,
                enabled,
                guardrails: Object.entries(rails).map(([key, value]) => ({ key, value })),
              })
            }
          >
            Save authority
          </Button>
        </Stack>
      ) : (
        <Text size="xs" c="dimmed" mt="sm">
          No authority to give{seat.milestone ? ` until ${seat.milestone}` : ''}.
        </Text>
      )}
      {seat.decisions.length > 0 && (
        <Stack gap={0} mt="sm" data-testid="seat-decisions">
          {seat.decisions.slice(0, 5).map((d, n) => (
            <Text size="xs" key={n}>
              {d.date_label}: {d.text}
            </Text>
          ))}
        </Stack>
      )}
    </Card>
  );
}

// --- the screen ----------------------------------------------------------------------------

export function OrganisationScreen() {
  const { slug = '' } = useParams();
  const org = useOrganisation(slug);
  const seats = useSeats(slug);
  const action = useOrgAction(slug);
  const [selected, setSelected] = useState<number | null>(null);
  if (org.isPending || seats.isPending) return <Loading />;
  if (!org.data) return <LoadError title="Organisation" error={org.error} />;
  if (!seats.data) return <LoadError title="Organisation" error={seats.error} />;
  const o = org.data;
  const unit = o.units.find((u) => u.id === selected) ?? null;
  const act: Act = (body) => action.mutate(body);
  const busy = action.isPending;
  return (
    <>
      <AreaOwner slug={slug} area="security" /> {/* PL-M17 */}
      <Title order={2} mb="xs">
        Organisation
      </Title>
      <Text c="dimmed" size="sm" mb="md" data-testid="org-summary">
        {o.members} members · {o.units.length} {o.units.length === 1 ? 'unit' : 'units'} ·
        coordination {percent(o.coordination_bp)}
      </Text>
      {action.error && (
        <Alert
          color="red"
          mb="sm"
          data-testid="org-error"
          withCloseButton
          onClose={() => action.reset()}
        >
          {action.error.message}
        </Alert>
      )}
      <Group align="flex-start" wrap="wrap" gap="md">
        <Card withBorder style={{ overflowX: 'auto', flex: '1 1 420px' }}>
          <CellDiagram org={o} selected={selected} onSelect={setSelected} />
        </Card>
        <Card withBorder style={{ flex: '1 1 420px' }}>
          <UnitPanel key={selected ?? ROOT} slug={slug} org={o} unit={unit} act={act} busy={busy} />
        </Card>
      </Group>
      <Stack mt="md">
        <CreateUnit org={o} act={act} busy={busy} />
        <Plans org={o} act={act} busy={busy} />
        <Title order={3}>Leadership</Title>
        <SimpleGrid cols={{ base: 1, md: 2 }}>
          {seats.data.map((s) => (
            <SeatCard
              key={`${s.key}-${s.holder?.person_id ?? 0}-${s.enabled}`}
              seat={s}
              act={act}
              busy={busy}
            />
          ))}
        </SimpleGrid>
      </Stack>
    </>
  );
}
