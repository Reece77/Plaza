// The Agency (spec 13.2 and 17; ADR PL-0006; PL-M5b): the federal agency by band: its budget
// and pressure, its priority levels, its capability levels, the era and the policy shocks
// it has answered, and the year's warnings (what it is watching or targeting) with Explain by
// band. Nothing here is an exact value; every band comes from the API.
import {
  Badge,
  Button,
  Card,
  Group,
  SegmentedControl,
  SimpleGrid,
  Stack,
  Table,
  Text,
  Title,
} from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState } from 'react';
import { useParams } from 'react-router';
import { WarningExplainDrawer } from '../components/AgencyExplain';
import { DataTable } from '../components/DataTable';
import { LoadError, Loading } from '../core/components/ScreenState';
import { useAgency, type AgencyData, type AgencyWarning, type TargetKind } from '../lib/api';
import { GENERATED_HINT, kindLabel, shockMark } from '../lib/agency';
import { monthName } from '../lib/council';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';

const helper = createColumnHelper<GameTableFeatures, AgencyWarning>();

interface Opened {
  target: { kind: TargetKind; id: number };
  title: string;
}

function WarningTable({
  rows,
  onExplain,
}: {
  rows: AgencyWarning[];
  onExplain: (o: Opened) => void;
}) {
  const columns = useMemo(
    () =>
      helper.columns([
        helper.accessor('name', { header: 'Subject' }),
        helper.accessor((r) => kindLabel(r.kind), { id: 'kind', header: 'Kind' }),
        helper.accessor((r) => (r.attention === 'targeted' ? 1 : 0), {
          id: 'attention',
          header: 'Attention',
          cell: ({ row }) => (
            <Badge
              color={row.original.attention === 'targeted' ? 'red' : 'orange'}
              variant="light"
              data-testid="warning-attention"
            >
              {row.original.attention}
            </Badge>
          ),
        }),
        helper.display({
          id: 'explain',
          header: '',
          cell: ({ row }) => (
            <Button
              size="compact-xs"
              variant="subtle"
              data-testid="warning-explain"
              onClick={() =>
                onExplain({
                  target: { kind: row.original.kind as TargetKind, id: row.original.target_id },
                  title: `Attention: ${row.original.name}`,
                })
              }
            >
              Explain
            </Button>
          ),
        }),
      ]),
    [onExplain],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: rows,
    getRowId: (r) => `${r.kind}-${r.target_id}`,
    initialState: { sorting: [{ id: 'attention', desc: true }] },
  });
  return (
    <DataTable
      table={table}
      label="The agency's warnings"
      rowTestId="warning-row"
      empty="Nothing draws the agency's attention this year."
    />
  );
}

/** One agency by band (PL-M14b: the FND, or Europe's once Europe is open). */
function AgencyPanel({ slug, agency: a }: { slug: string; agency: AgencyData }) {
  const [opened, setOpened] = useState<Opened | null>(null);
  const onExplain = useMemo(() => (o: Opened) => setOpened(o), []);
  return (
    <Stack gap="md">
      <Title order={2} data-testid="agency-name">
        {a.name}
      </Title>
      <SimpleGrid cols={{ base: 1, md: 3 }}>
        <Card withBorder data-testid="agency-budget">
          <Text fw={600}>Budget</Text>
          <Text size="sm">
            {a.budget} ({a.budget_trend})
          </Text>
        </Card>
        <Card withBorder data-testid="agency-pressure">
          <Text fw={600}>Political pressure</Text>
          <Text size="sm">{a.pressure}</Text>
        </Card>
        <Card withBorder data-testid="agency-era">
          <Text fw={600}>Era</Text>
          <Text size="sm">{a.era}</Text>
          {a.custody && (
            <Badge color="red" variant="light" mt={4}>
              The leader is in custody
            </Badge>
          )}
        </Card>
      </SimpleGrid>
      <SimpleGrid cols={{ base: 1, md: 2 }}>
        <Card withBorder data-testid="agency-capabilities">
          <Text fw={600} mb={4}>
            Capabilities
          </Text>
          <Table>
            <Table.Tbody>
              {a.capabilities.map((c) => (
                <Table.Tr key={c.key}>
                  <Table.Td>{c.label}</Table.Td>
                  <Table.Td className="tst-num">level {c.level} of 5</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Card>
        <Card withBorder data-testid="agency-priorities">
          <Text fw={600} mb={4}>
            Priorities
          </Text>
          <Table>
            <Table.Tbody>
              {a.priorities.map((p) => (
                <Table.Tr key={p.product}>
                  <Table.Td>{p.name}</Table.Td>
                  <Table.Td className="tst-num">level {p.level} of 100</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Card>
      </SimpleGrid>
      <Title order={4}>Warnings ({a.warnings_year > 0 ? a.warnings_year : 'none yet'})</Title>
      <WarningTable rows={a.warnings} onExplain={onExplain} />
      <Title order={4}>Policy shocks</Title>
      <Stack gap={2} data-testid="agency-shocks">
        {a.shocks.length === 0 && <Text size="sm">None yet.</Text>}
        {a.shocks.map((s) => (
          <Group key={`${s.year}-${s.month}-${s.title}`} gap="sm">
            <Text size="sm" c="dimmed" className="tst-num">
              {monthName(s.month)} {s.year}
            </Text>
            <Text size="sm">{s.title}</Text>
            {shockMark(s) && (
              <Badge
                size="xs"
                variant="outline"
                color="gray"
                title={GENERATED_HINT}
                data-testid="shock-generated"
              >
                {shockMark(s)}
              </Badge>
            )}
          </Group>
        ))}
      </Stack>
      <Text size="xs" c="dimmed" data-testid="agency-death-note">
        {a.death_note}
      </Text>
      {opened && (
        <WarningExplainDrawer
          slug={slug}
          target={opened.target}
          title={opened.title}
          onClose={() => setOpened(null)}
        />
      )}
    </Stack>
  );
}

export function AgencyScreen() {
  const { slug = '' } = useParams();
  const agency = useAgency(slug);
  const [shown, setShown] = useState('home');
  if (agency.isPending) return <Loading />;
  if (!agency.data) return <LoadError title="Agency" error={agency.error} />;
  const { abroad } = agency.data;
  const a = shown === 'abroad' && abroad ? abroad : agency.data;
  return (
    <Stack gap="md" data-testid="agency-screen">
      {abroad && (
        <SegmentedControl
          value={shown}
          onChange={setShown}
          data={[
            { value: 'home', label: agency.data.name },
            { value: 'abroad', label: abroad.name },
          ]}
          aria-label="Agency"
          data-testid="agency-select"
          style={{ alignSelf: 'flex-start' }}
        />
      )}
      <AgencyPanel key={a.name} slug={slug} agency={a} />
    </Stack>
  );
}
