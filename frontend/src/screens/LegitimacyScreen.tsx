// Legitimacy (ADR PL-0018; PL-M19): the lawful group's businesses, the exit's four conditions with
// progress and Explain, the scrutiny and tracing bands, and the exit itself. Every value, share
// and band comes from the API; this screen computes nothing.
import {
  Alert,
  Badge,
  Button,
  Card,
  Drawer,
  Group,
  Modal,
  Progress,
  SimpleGrid,
  Stack,
  Table,
  Text,
  Title,
} from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState } from 'react';
import { Link, useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoney } from '../core/lib/format';
import {
  useLegitimacy,
  useLegitimacyAction,
  useLegitimacyExplain,
  type ExitCondition,
  type GroupBusiness,
  type LegitimacyActionBody,
  type LegitimacyData,
} from '../lib/api';
import { conditionText, legitimacyValue, riskColour } from '../lib/legitimacy';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';

interface Pending {
  title: string;
  text: string;
  body: LegitimacyActionBody;
}

const helper = createColumnHelper<GameTableFeatures, GroupBusiness>();

function ExplainDrawer({
  slug,
  subject,
  onClose,
}: {
  slug: string;
  subject: string;
  onClose: () => void;
}) {
  const explain = useLegitimacyExplain(slug, subject);
  return (
    <Drawer
      opened
      onClose={onClose}
      position="right"
      size="md"
      title={explain.data?.title ?? 'Explain'}
    >
      {explain.isPending && <Text size="sm">Loading…</Text>}
      {explain.data && (
        <Stack gap="sm" data-testid="legitimacy-explain">
          <Table withTableBorder>
            <Table.Tbody>
              {explain.data.lines.map((l, i) => (
                <Table.Tr key={`${l.label}-${i}`} data-testid="legitimacy-explain-line">
                  <Table.Td>{l.label}</Table.Td>
                  <Table.Td className="tst-num">
                    {legitimacyValue(l.value, l.unit, l.text)}
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
          <Text size="sm" c="dimmed">
            {explain.data.note}
          </Text>
        </Stack>
      )}
      {explain.error && <Text c="red">{explain.error.message}</Text>}
    </Drawer>
  );
}

function ConditionCard({
  condition,
  onExplain,
}: {
  condition: ExitCondition;
  onExplain: () => void;
}) {
  return (
    <Card withBorder padding="sm" data-testid={`condition-${condition.key}`}>
      <Group justify="space-between" wrap="nowrap">
        <Text fw={600} size="sm">
          {condition.label}
        </Text>
        <Badge variant="light" color={condition.met ? 'teal' : 'gray'} style={{ flexShrink: 0 }}>
          {condition.met ? 'met' : 'not met'}
        </Badge>
      </Group>
      <Text size="sm" my={6}>
        {conditionText(condition)}
      </Text>
      <Progress
        value={condition.progress_pct}
        color={condition.met ? 'teal' : 'blue'}
        aria-label={`${condition.label}: progress`}
      />
      <Button size="compact-xs" variant="subtle" mt={6} onClick={onExplain}>
        Explain
      </Button>
    </Card>
  );
}

function RiskLine({
  label,
  band,
  testId,
  onExplain,
}: {
  label: string;
  band: string;
  testId: string;
  onExplain: () => void;
}) {
  return (
    <Group gap="xs">
      <Text size="sm">{label}</Text>
      <Badge variant="light" color={riskColour(band)} data-testid={testId}>
        {band}
      </Badge>
      <Button
        size="compact-xs"
        variant="subtle"
        onClick={onExplain}
        aria-label={`Explain ${label}`}
      >
        Explain
      </Button>
    </Group>
  );
}

function ExitPanel({
  data,
  slug,
  ask,
}: {
  data: LegitimacyData;
  slug: string;
  ask: (p: Pending) => void;
}) {
  if (data.status === 'complete') {
    return (
      <Alert color="teal" data-testid="exit-panel">
        The exit is made. <Link to={`/game/${slug}/exit`}>See the result</Link>
      </Alert>
    );
  }
  if (data.in_review) {
    return (
      <Alert color="yellow" title="The exit is under review" data-testid="exit-panel">
        <Stack gap="xs">
          <Text size="sm" data-testid="review-progress">
            {data.review_months_done} of {data.review_months} months done. Every condition must hold
            each month; one that breaks fails the exit.
          </Text>
          <Group>
            <Button
              size="xs"
              variant="default"
              disabled={!data.can_act}
              data-testid="withdraw-exit"
              onClick={() =>
                ask({
                  title: 'Withdraw the exit?',
                  text: 'The review ends without a result. The exit can be declared again at once.',
                  body: { kind: 'withdraw_exit' },
                })
              }
            >
              Withdraw
            </Button>
          </Group>
        </Stack>
      </Alert>
    );
  }
  return (
    <Group data-testid="exit-panel">
      <Button
        disabled={!data.can_declare}
        data-testid="declare-exit"
        onClick={() =>
          ask({
            title: 'Declare the exit?',
            text: `A review of ${data.review_months} months begins, and scrutiny peaks. Every condition must hold each month. A failed review means a wait before the next.`,
            body: { kind: 'declare_exit' },
          })
        }
      >
        Declare the exit
      </Button>
      <Text size="sm" c="dimmed">
        {data.status === 'waiting'
          ? `The last review failed. The exit can be declared again from ${data.wait_until}.`
          : data.status === 'ready'
            ? 'Every condition you can see is met.'
            : 'Open when every condition is met.'}
      </Text>
    </Group>
  );
}

export function LegitimacyScreen() {
  const { slug = '' } = useParams();
  const legitimacy = useLegitimacy(slug);
  const act = useLegitimacyAction(slug);
  const [explained, setExplained] = useState<string | null>(null);
  const [pending, setPending] = useState<Pending | null>(null);
  const canAct = legitimacy.data?.can_act ?? false;
  const rows = useMemo(() => legitimacy.data?.businesses ?? [], [legitimacy.data]);
  const ask = (p: Pending) => {
    act.reset();
    setPending(p);
  };
  const columns = useMemo(
    () =>
      helper.columns([
        helper.accessor('type_name', { header: 'Business' }),
        helper.accessor('plaza', { header: 'Plaza' }),
        helper.accessor('level', {
          header: 'Level',
          cell: ({ row }) => (
            <span data-testid="business-level">
              {row.original.level} of {row.original.max_level}
              {row.original.building_until && ` (building until ${row.original.building_until})`}
            </span>
          ),
        }),
        helper.accessor('value_cents', {
          header: 'Value',
          cell: ({ getValue }) => <span className="tst-num">{formatMoney(getValue())}</span>,
        }),
        helper.accessor('revenue_cents', {
          header: 'Revenue last month',
          cell: ({ getValue }) => <span className="tst-num">{formatMoney(getValue())}</span>,
        }),
        helper.accessor('costs_cents', {
          header: 'Costs',
          cell: ({ getValue }) => <span className="tst-num">{formatMoney(getValue())}</span>,
        }),
        helper.accessor('clean_months', {
          header: 'Clean record',
          cell: ({ row }) => (
            <span data-testid="business-clean">
              {row.original.clean_months} of {row.original.clean_needed} months
            </span>
          ),
        }),
        helper.accessor('last_reset', {
          header: 'Last set back',
          cell: ({ getValue }) => getValue() ?? '',
        }),
        helper.display({
          id: 'actions',
          header: '',
          cell: ({ row }) => {
            const b = row.original;
            return (
              <Group gap={4} wrap="nowrap">
                <Button
                  size="compact-xs"
                  variant="light"
                  data-testid="expand-business"
                  disabled={!canAct || b.frozen || b.expand_cost_cents === null}
                  onClick={() =>
                    ask({
                      title: `Expand ${b.type_name} in ${b.plaza}?`,
                      text: `It costs ${formatMoney(b.expand_cost_cents ?? 0)} from clean cash.`,
                      body: { kind: 'expand_business', front_id: b.front_id },
                    })
                  }
                >
                  Expand
                </Button>
                <Button
                  size="compact-xs"
                  variant="subtle"
                  color="red"
                  data-testid="leave-group"
                  disabled={!canAct}
                  onClick={() =>
                    ask({
                      title: `Move ${b.type_name} out of the group?`,
                      text: 'Its clean record is lost, and its extra levels are sold at their value.',
                      body: { kind: 'leave_group', front_id: b.front_id },
                    })
                  }
                >
                  Move out
                </Button>
              </Group>
            );
          },
        }),
      ]),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [canAct],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: rows,
    getRowId: (b) => String(b.front_id),
  });
  if (legitimacy.isPending) return <Loading />;
  if (!legitimacy.data) return <LoadError title="Legitimacy" error={legitimacy.error} />;
  const d = legitimacy.data;
  return (
    <Stack gap="md" data-testid="legitimacy-screen">
      <Title order={2}>Legitimacy</Title>
      <Text size="sm" c="dimmed">
        The way out: enough clean wealth in lawful businesses that have run clean for years, low
        heat, and no open case on the leader. The closer it comes, the harder the group is examined.
      </Text>
      <SimpleGrid cols={{ base: 1, sm: 2, lg: 4 }}>
        {d.conditions.map((c) => (
          <ConditionCard key={c.key} condition={c} onExplain={() => setExplained(c.key)} />
        ))}
      </SimpleGrid>
      {d.founded && (
        <>
          <Group gap="xl">
            <RiskLine
              label="Scrutiny"
              band={d.scrutiny_band}
              testId="scrutiny-band"
              onExplain={() => setExplained('scrutiny')}
            />
            <RiskLine
              label="Asset tracing"
              band={d.trace_band}
              testId="trace-band"
              onExplain={() => setExplained('trace')}
            />
            {d.last_trace && (
              <Text size="sm">
                Last trace: {d.last_trace}, {formatMoney(d.last_trace_cents)} taken
              </Text>
            )}
          </Group>
          <ExitPanel data={d} slug={slug} ask={ask} />
        </>
      )}
      <Group gap="xl">
        <Text size="sm">
          Group value: <b data-testid="group-value">{formatMoney(d.group_value_cents)}</b>
        </Text>
        <Text size="sm">
          Clean cash: <b>{formatMoney(d.clean_cash_cents)}</b>
        </Text>
        <Text size="sm">
          Leader&apos;s account: <b>{formatMoney(d.leader_account_cents)}</b>
        </Text>
      </Group>
      {!d.founded && (
        <Group>
          <Button
            disabled={!d.can_found}
            data-testid="found-group"
            onClick={() =>
              ask({
                title: 'Found the lawful group?',
                text: 'It costs nothing. Fronts you move into it stop laundering for good.',
                body: { kind: 'found_group' },
              })
            }
          >
            Found the group
          </Button>
          <Text size="sm" c="dimmed">
            {d.can_found
              ? 'You have a front to start with.'
              : 'It needs a front that is not frozen.'}
          </Text>
        </Group>
      )}
      {d.founded && (
        <DataTable
          table={table}
          label="The lawful group"
          rowTestId="business-row"
          empty="No front has joined the group yet."
        />
      )}
      {d.founded && d.candidates.length > 0 && (
        <Stack gap={4}>
          <Title order={4}>Fronts outside the group</Title>
          <Table withTableBorder>
            <Table.Tbody>
              {d.candidates.map((f) => (
                <Table.Tr key={f.front_id} data-testid="candidate-row">
                  <Table.Td>{f.type_name}</Table.Td>
                  <Table.Td>{f.plaza}</Table.Td>
                  <Table.Td className="tst-num">{formatMoney(f.value_cents)}</Table.Td>
                  <Table.Td>launders {formatMoney(f.planned_cents)} a month</Table.Td>
                  <Table.Td>
                    <Button
                      size="compact-xs"
                      variant="light"
                      data-testid="join-group"
                      disabled={!d.can_act || f.frozen}
                      onClick={() =>
                        ask({
                          title: `Move ${f.type_name} in ${f.plaza} into the group?`,
                          text: 'It stops laundering, and its clean record starts at 0.',
                          body: { kind: 'join_group', front_id: f.front_id },
                        })
                      }
                    >
                      Move in
                    </Button>
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Stack>
      )}
      {d.attempts.length > 0 && (
        <Stack gap={4}>
          <Title order={4}>Past attempts</Title>
          <Table withTableBorder data-testid="exit-attempts">
            <Table.Tbody>
              {d.attempts.map((a) => (
                <Table.Tr key={`${a.started}-${a.ended}`}>
                  <Table.Td>{a.started}</Table.Td>
                  <Table.Td>{a.ended}</Table.Td>
                  <Table.Td>{a.outcome}</Table.Td>
                  <Table.Td>{a.causes.join('; ')}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Stack>
      )}
      {pending && (
        <Modal opened onClose={() => setPending(null)} title={pending.title}>
          <Stack gap="sm" data-testid="legitimacy-confirm">
            <Text size="sm">{pending.text}</Text>
            {act.error && (
              <Alert color="red" variant="light" data-testid="legitimacy-error">
                {act.error.message}
              </Alert>
            )}
            <Group justify="flex-end">
              <Button variant="subtle" onClick={() => setPending(null)}>
                Cancel
              </Button>
              <Button
                data-testid="legitimacy-confirm-yes"
                loading={act.isPending}
                onClick={() => act.mutate(pending.body, { onSuccess: () => setPending(null) })}
              >
                Confirm
              </Button>
            </Group>
          </Stack>
        </Modal>
      )}
      {explained && (
        <ExplainDrawer slug={slug} subject={explained} onClose={() => setExplained(null)} />
      )}
    </Stack>
  );
}
