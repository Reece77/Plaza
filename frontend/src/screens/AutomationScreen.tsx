// The Automation screen (PL-M17; ADR PL-0017; TST's model): the five areas, each with its owner
// (picked by displayed fit band), money limit, priority, guardrails and last month's work; the
// owners' records; and the one-off proposals that wait for the player. Every value, band and
// reason comes from the API: the owners' true scores and the month's draws never reach here.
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
  Switch,
  Table,
  Text,
  Title,
} from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState } from 'react';
import { useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoney } from '../core/lib/format';
import {
  useAutomation,
  useAutomationAction,
  type AutomationActionBody,
  type AutomationArea,
  type AutomationPerson,
  type AutomationProposal,
} from '../lib/api';
import {
  centsToDollars,
  dollarsToCents,
  fitColor,
  kpiTrend,
  kpiValue,
  lastMonthLabel,
} from '../lib/automation';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';

type Act = (body: AutomationActionBody) => void;
const YOU = 'you';

function personLabel(p: AutomationPerson): string {
  const seat = p.seat ? `, ${p.seat}` : '';
  return `${p.name} (${p.role}${seat}; fit ${p.fit})`;
}

function OwnerPicker({ area, act, busy }: { area: AutomationArea; act: Act; busy: boolean }) {
  if (area.status === 'cannot') {
    return (
      <Text size="xs" c="dimmed" data-testid={`cannot-${area.key}`}>
        {area.cannot_reason}
      </Text>
    );
  }
  const people = [...area.candidates];
  if (area.owner && !people.some((p) => p.id === area.owner?.id)) people.unshift(area.owner);
  const data = [
    { value: YOU, label: 'You' },
    ...people.map((p) => ({ value: String(p.id), label: personLabel(p) })),
  ];
  return (
    <Select
      size="xs"
      data={data}
      value={area.owner ? String(area.owner.id) : YOU}
      allowDeselect={false}
      disabled={busy}
      aria-label={`${area.label} owner`}
      data-testid={`owner-${area.key}`}
      onChange={(v) =>
        act({
          kind: 'set_area_owner',
          area: area.key,
          owner_id: v === null || v === YOU ? null : Number(v),
        })
      }
    />
  );
}

function LimitInput({ area, act, busy }: { area: AutomationArea; act: Act; busy: boolean }) {
  return (
    <NumberInput
      key={`${area.key}-${area.limit_cents}`}
      size="xs"
      w={120}
      prefix="$"
      thousandSeparator=","
      min={0}
      allowDecimal={false}
      defaultValue={centsToDollars(area.limit_cents)}
      disabled={busy}
      aria-label={`${area.label} limit`}
      data-testid={`limit-${area.key}`}
      onBlur={(e) => {
        const dollars = Number(e.currentTarget.value.replace(/[$,]/g, ''));
        const cents = dollarsToCents(dollars);
        if (Number.isFinite(dollars) && cents !== area.limit_cents) {
          act({ kind: 'set_area_limit', area: area.key, limit_cents: cents });
        }
      }}
    />
  );
}

function PriorityInput({ area, act, busy }: { area: AutomationArea; act: Act; busy: boolean }) {
  return (
    <NumberInput
      key={`${area.key}-${area.priority}`}
      size="xs"
      w={64}
      min={0}
      max={9}
      allowDecimal={false}
      defaultValue={area.priority}
      disabled={busy}
      aria-label={`${area.label} priority`}
      onBlur={(e) => {
        const value = Number(e.currentTarget.value);
        if (Number.isInteger(value) && value !== area.priority) {
          act({ kind: 'set_area_priority', area: area.key, priority: value });
        }
      }}
    />
  );
}

const helper = createColumnHelper<GameTableFeatures, AutomationArea>();

function AreaTable({ areas, act, busy }: { areas: AutomationArea[]; act: Act; busy: boolean }) {
  const columns = useMemo(
    () =>
      helper.columns([
        helper.accessor('label', {
          header: 'Area',
          cell: ({ row }) => (
            <Text size="sm" fw={600} title={row.original.does}>
              {row.original.label}
            </Text>
          ),
        }),
        helper.display({
          id: 'owner',
          header: 'Owner',
          cell: ({ row }) => <OwnerPicker area={row.original} act={act} busy={busy} />,
        }),
        helper.display({
          id: 'fit',
          header: 'Fit',
          cell: ({ row }) =>
            row.original.owner ? (
              <Badge color={fitColor(row.original.owner.fit)} variant="light">
                {row.original.owner.fit}
              </Badge>
            ) : null,
        }),
        helper.display({
          id: 'temper',
          header: 'Temper', // PL-M18: cautious holds output back while heat is raised or worse
          cell: ({ row }) =>
            row.original.owner ? (
              <Select
                size="xs"
                w={110}
                data={[
                  { value: 'steady', label: 'Steady' },
                  { value: 'cautious', label: 'Cautious' },
                ]}
                value={row.original.owner.temper ?? 'steady'}
                disabled={busy}
                allowDeselect={false}
                aria-label={`${row.original.label} owner's temper`}
                data-testid={`temper-${row.original.key}`}
                onChange={(v) =>
                  v &&
                  row.original.owner &&
                  act({
                    kind: 'set_owner_temper',
                    person_id: row.original.owner.id,
                    temper: v === 'cautious' ? 'cautious' : 'steady',
                  })
                }
              />
            ) : null,
        }),
        helper.display({
          id: 'limit',
          header: 'Limit a decision',
          cell: ({ row }) => <LimitInput area={row.original} act={act} busy={busy} />,
        }),
        helper.display({
          id: 'priority',
          header: 'Priority',
          cell: ({ row }) => <PriorityInput area={row.original} act={act} busy={busy} />,
        }),
        helper.display({
          id: 'events',
          header: 'Answers events',
          cell: ({ row }) => (
            <Switch
              size="xs"
              checked={row.original.answer_events}
              disabled={busy}
              aria-label={`${row.original.label} answers events`}
              onChange={(e) =>
                act({
                  kind: 'set_area_options',
                  area: row.original.key,
                  answer_events: e.currentTarget.checked,
                })
              }
            />
          ),
        }),
        helper.accessor((a) => lastMonthLabel(a), { id: 'last', header: 'Last month' }),
        helper.accessor('proposals_waiting', { header: 'Waiting' }),
      ]),
    [act, busy],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: areas,
    getRowId: (a) => a.key,
  });
  return <DataTable table={table} label="Areas" rowTestId="area-row" />;
}

function AreaCard({ area, act, busy }: { area: AutomationArea; act: Act; busy: boolean }) {
  return (
    <Card withBorder data-testid={`area-card-${area.key}`}>
      <Stack gap={6}>
        <Group justify="space-between">
          <Text fw={600}>{area.label}</Text>
          {area.owner && (
            <Text size="xs" c="dimmed">
              {area.owner.name} · {area.energy} of the owner&apos;s month · cap{' '}
              {formatMoney(area.monthly_cap_cents)} a month
            </Text>
          )}
        </Group>
        <Text size="xs" c="dimmed">
          {area.does}
        </Text>
        {area.kpis.length > 0 && (
          <Group gap="lg">
            {area.kpis.map((k) => (
              <Text key={k.key} size="sm">
                {k.label}: {kpiValue(k)} {kpiTrend(k)}
              </Text>
            ))}
          </Group>
        )}
        {area.guardrails.map((g) => (
          <Group key={g.key} gap="xs">
            <Text size="sm">{g.label}</Text>
            <NumberInput
              key={`${g.key}-${g.value}`}
              size="xs"
              w={80}
              min={g.min}
              max={g.max}
              allowDecimal={false}
              defaultValue={g.value}
              disabled={busy}
              aria-label={g.label}
              data-testid={`guardrail-${area.key}-${g.key}`}
              onBlur={(e) => {
                const value = Number(e.currentTarget.value);
                if (Number.isInteger(value) && value !== g.value) {
                  act({ kind: 'set_guardrail', area: area.key, key: g.key, value });
                }
              }}
            />
            <Text size="xs" c="dimmed">
              {g.min} to {g.max}, default {g.default}
            </Text>
          </Group>
        ))}
        {area.record.length > 0 && (
          <Table withTableBorder fz="xs" data-testid={`record-${area.key}`}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Year</Table.Th>
                <Table.Th>Months</Table.Th>
                <Table.Th>Decisions</Table.Th>
                <Table.Th>Events answered</Table.Th>
                <Table.Th>Proposals</Table.Th>
                <Table.Th>Approved</Table.Th>
                <Table.Th>Declined</Table.Th>
                <Table.Th>Lapsed</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {area.record.map((r) => (
                <Table.Tr key={r.year}>
                  <Table.Td>{r.year}</Table.Td>
                  <Table.Td>{r.months}</Table.Td>
                  <Table.Td>{r.decisions}</Table.Td>
                  <Table.Td>{r.events_answered}</Table.Td>
                  <Table.Td>{r.proposals}</Table.Td>
                  <Table.Td>{r.approved}</Table.Td>
                  <Table.Td>{r.declined}</Table.Td>
                  <Table.Td>{r.expired}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        )}
      </Stack>
    </Card>
  );
}

function ProposalRow({ p, act, busy }: { p: AutomationProposal; act: Act; busy: boolean }) {
  const [modify, setModify] = useState(false);
  const [dollars, setDollars] = useState<number | null>(
    p.amount_cents === null || p.amount_cents === undefined ? null : centsToDollars(p.amount_cents),
  );
  const answer = (approve: boolean, amount: number | null = null) =>
    act({
      kind: 'answer_proposal',
      proposal_id: p.id,
      approve,
      amount_cents: amount === null ? null : dollarsToCents(amount),
    });
  return (
    <Table.Tr data-testid="proposal-row">
      <Table.Td>{p.area_label}</Table.Td>
      <Table.Td>{p.owner_name}</Table.Td>
      <Table.Td>{p.text}</Table.Td>
      <Table.Td>{formatMoney(p.commitment_cents)}</Table.Td>
      <Table.Td>{p.expires_label}</Table.Td>
      <Table.Td>
        <Group gap={4} wrap="nowrap">
          {modify && dollars !== null ? (
            <>
              <NumberInput
                size="xs"
                w={110}
                prefix="$"
                thousandSeparator=","
                min={0}
                allowDecimal={false}
                value={dollars}
                onChange={(v) => setDollars(typeof v === 'number' ? v : null)}
                aria-label="Amount"
              />
              <Button size="compact-xs" disabled={busy} onClick={() => answer(true, dollars)}>
                Approve at this
              </Button>
            </>
          ) : (
            <>
              <Button
                size="compact-xs"
                disabled={busy}
                onClick={() => answer(true)}
                data-testid="proposal-approve"
              >
                Approve
              </Button>
              {p.amount_cents !== null && p.amount_cents !== undefined && (
                <Button size="compact-xs" variant="light" onClick={() => setModify(true)}>
                  Modify
                </Button>
              )}
            </>
          )}
          <Button
            size="compact-xs"
            variant="subtle"
            color="red"
            disabled={busy}
            onClick={() => answer(false)}
            data-testid="proposal-decline"
          >
            Decline
          </Button>
        </Group>
      </Table.Td>
    </Table.Tr>
  );
}

export function AutomationScreen() {
  const { slug = '' } = useParams();
  const automation = useAutomation(slug);
  const action = useAutomationAction(slug);
  const act = useMemo<Act>(() => (body) => action.mutate(body), [action]);
  if (automation.isPending) return <Loading />;
  if (!automation.data) return <LoadError title="Automation" error={automation.error} />;
  const { areas, proposals, owner_energy: energy } = automation.data;
  const busy = action.isPending;
  return (
    <Stack gap="md" data-testid="automation-screen">
      <Group justify="space-between">
        <Title order={2}>Automation</Title>
        <Button
          onClick={() => act({ kind: 'automate_all' })}
          loading={busy}
          data-testid="automate-all"
        >
          Automate everything
        </Button>
      </Group>
      <Text size="sm" c="dimmed">
        An owner decides each month within the area&apos;s limit a decision; one-offs come to you as
        proposals. Each owner has {energy} points of a month to spend across the areas they run, and
        runs every one of them less well past {automation.data.free_areas}. Their results show how
        well they run it.
      </Text>
      {action.error && <Alert color="red">{action.error.message}</Alert>}
      <AreaTable areas={areas} act={act} busy={busy} />
      <Title order={3}>Proposals</Title>
      {proposals.length === 0 ? (
        <Text size="sm" c="dimmed" data-testid="no-proposals">
          No proposal waits for you.
        </Text>
      ) : (
        <Table withTableBorder data-testid="proposals">
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Area</Table.Th>
              <Table.Th>Owner</Table.Th>
              <Table.Th>Proposal</Table.Th>
              <Table.Th>Commits</Table.Th>
              <Table.Th>Lapses</Table.Th>
              <Table.Th />
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {proposals.map((p) => (
              <ProposalRow key={p.id} p={p} act={act} busy={busy} />
            ))}
          </Table.Tbody>
        </Table>
      )}
      <SimpleGrid cols={{ base: 1, lg: 2 }}>
        {areas
          .filter((a) => a.status === 'automated')
          .map((a) => (
            <AreaCard key={a.key} area={a} act={act} busy={busy} />
          ))}
      </SimpleGrid>
    </Stack>
  );
}
