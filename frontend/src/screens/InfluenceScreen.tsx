// Influence (spec 13.5 and 17; ADR PL-0016; PL-M16): reach by plaza and institution type, with
// its level, target, months to the target, monthly cost, exposure and informant-risk bands and
// any cooldown; a target is set through a confirm dialog, and each line has Explain. Every level,
// cost and band comes from the API; this screen computes nothing.
import {
  Alert,
  Badge,
  Button,
  Drawer,
  Group,
  Modal,
  Select,
  Stack,
  Table,
  Text,
  Title,
} from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState } from 'react';
import { useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { formatMoney } from '../core/lib/format';
import { LoadError, Loading } from '../core/components/ScreenState';
import {
  useInfluence,
  useInfluenceAction,
  useInfluenceExplain,
  type ReachExplainLine,
  type ReachLine,
} from '../lib/api';
import { levelOptions, reachBandColour, reachValue, toTarget } from '../lib/influence';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';

interface Row extends ReachLine {
  plazaId: number;
  plaza: string;
}

interface Picked {
  plazaId: number;
  plaza: string;
  institution: string;
  label: string;
  target: number;
}

const helper = createColumnHelper<GameTableFeatures, Row>();

function Band({ band, testId }: { band: string; testId: string }) {
  return (
    <Badge variant="light" color={reachBandColour(band)} data-testid={testId}>
      {band}
    </Badge>
  );
}

function ExplainSection({ title, lines }: { title: string; lines: ReachExplainLine[] }) {
  if (lines.length === 0) return null;
  return (
    <Stack gap={4}>
      <Text size="sm" fw={600}>
        {title}
      </Text>
      <Table withTableBorder>
        <Table.Tbody>
          {lines.map((l) => (
            <Table.Tr key={l.label} data-testid="reach-explain-line">
              <Table.Td>{l.label}</Table.Td>
              <Table.Td className="tst-num">{reachValue(l.value, l.unit, l.text)}</Table.Td>
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </Stack>
  );
}

function ReachExplainDrawer({
  slug,
  line,
  onClose,
}: {
  slug: string;
  line: Picked;
  onClose: () => void;
}) {
  const explain = useInfluenceExplain(slug, {
    plazaId: line.plazaId,
    institution: line.institution,
  });
  return (
    <Drawer
      opened
      onClose={onClose}
      position="right"
      size="md"
      title={`${line.label} reach in ${line.plaza}`}
    >
      {explain.isPending && <Text size="sm">Loading…</Text>}
      {explain.data && (
        <Stack gap="sm" data-testid="reach-explain">
          <Text size="sm">
            Level <b>{explain.data.level}</b>, target <b>{explain.data.target}</b>
          </Text>
          <ExplainSection title="Cost" lines={explain.data.cost} />
          <ExplainSection title="Build and decay" lines={explain.data.build} />
          <ExplainSection title="Resets" lines={explain.data.resets} />
          <ExplainSection title="What it lowers" lines={explain.data.relief} />
          <ExplainSection title="Exposure" lines={explain.data.exposure} />
          <ExplainSection title="Informant risk" lines={explain.data.risk} />
        </Stack>
      )}
      {explain.error && <Text c="red">{explain.error.message}</Text>}
    </Drawer>
  );
}

function SetTargetDialog({
  slug,
  line,
  labels,
  onClose,
}: {
  slug: string;
  line: Picked;
  labels: string[];
  onClose: () => void;
}) {
  const act = useInfluenceAction(slug);
  const [level, setLevel] = useState<string | null>(String(line.target));
  const chosen = Number(level ?? line.target);
  return (
    <Modal opened onClose={onClose} title={`Set ${line.label} reach in ${line.plaza}`} size="md">
      <Stack gap="sm" data-testid="reach-confirm">
        <Select
          label="Target level"
          data={levelOptions(labels)}
          value={level}
          onChange={setLevel}
          allowDeselect={false}
          data-testid="reach-level"
          comboboxProps={{ withinPortal: false }}
        />
        <Text size="xs" c="dimmed">
          Reach is paid for monthly from dirty cash and built a step a month while paid in full; a
          lower target lets it decay. The monthly cost follows the target.
        </Text>
        {act.error && (
          <Alert color="red" variant="light" data-testid="reach-error">
            {act.error.message}
          </Alert>
        )}
        <Group justify="flex-end">
          <Button variant="subtle" onClick={onClose}>
            Cancel
          </Button>
          <Button
            data-testid="reach-confirm-set"
            loading={act.isPending}
            disabled={chosen === line.target}
            onClick={() =>
              act.mutate(
                {
                  kind: 'set_reach',
                  plaza_id: line.plazaId,
                  institution: line.institution,
                  level: chosen,
                },
                { onSuccess: onClose },
              )
            }
          >
            Confirm
          </Button>
        </Group>
      </Stack>
    </Modal>
  );
}

export function InfluenceScreen() {
  const { slug = '' } = useParams();
  const influence = useInfluence(slug);
  const [explained, setExplained] = useState<Picked | null>(null);
  const [setting, setSetting] = useState<Picked | null>(null);
  const rows = useMemo<Row[]>(
    () =>
      (influence.data?.plazas ?? []).flatMap((p) =>
        p.lines.map((l) => ({ ...l, plazaId: p.plaza_id, plaza: p.name })),
      ),
    [influence.data],
  );
  const columns = useMemo(() => {
    const pick = (r: Row): Picked => ({
      plazaId: r.plazaId,
      plaza: r.plaza,
      institution: r.institution,
      label: r.label,
      target: r.target,
    });
    return helper.columns([
      helper.accessor('plaza', { header: 'Plaza' }),
      helper.accessor('label', { header: 'Institution' }),
      helper.accessor('level', {
        header: 'Level',
        cell: ({ row }) => (
          <span data-testid="reach-level-cell">
            {row.original.level} — {row.original.level_label}
          </span>
        ),
      }),
      helper.accessor('target', {
        header: 'Target',
        cell: ({ row }) => (
          <span data-testid="reach-target">
            {row.original.target} — {row.original.target_label}
          </span>
        ),
      }),
      helper.accessor('months_to_target', {
        header: 'To target',
        cell: ({ getValue }) => toTarget(getValue()),
      }),
      helper.accessor('cost_cents', {
        header: 'Monthly cost',
        cell: ({ getValue }) => (
          <span className="tst-num" data-testid="reach-cost">
            {formatMoney(getValue())}
          </span>
        ),
      }),
      helper.accessor('exposure_band', {
        header: 'Exposure',
        cell: ({ getValue }) => <Band band={getValue()} testId="reach-exposure" />,
      }),
      helper.accessor('risk_band', {
        header: 'Informant risk',
        cell: ({ getValue }) => <Band band={getValue()} testId="reach-risk" />,
      }),
      helper.display({
        id: 'cooldown',
        header: 'Cooldown',
        cell: ({ row }) =>
          row.original.cooling ? (
            <Badge color="red" variant="light" data-testid="reach-cooling">
              Lost until {row.original.cooling_until}
            </Badge>
          ) : (
            ''
          ),
      }),
      helper.display({
        id: 'actions',
        header: '',
        cell: ({ row }) => (
          <Group gap={4} wrap="nowrap">
            <Button
              size="compact-xs"
              variant="light"
              data-testid="reach-set"
              disabled={row.original.cooling}
              onClick={() => setSetting(pick(row.original))}
            >
              Set target
            </Button>
            <Button
              size="compact-xs"
              variant="subtle"
              data-testid="reach-explain-open"
              onClick={() => setExplained(pick(row.original))}
            >
              Explain
            </Button>
          </Group>
        ),
      }),
    ]);
  }, []);
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: rows,
    getRowId: (r) => `${r.plazaId}-${r.institution}`,
  });
  if (influence.isPending) return <Loading />;
  if (!influence.data) return <LoadError title="Influence" error={influence.error} />;
  const d = influence.data;
  return (
    <Stack gap="md" data-testid="influence-screen">
      <Title order={2}>Influence</Title>
      <Group gap="xl">
        <Text size="sm">
          Monthly cost: <b data-testid="influence-cost">{formatMoney(d.monthly_cost_cents)}</b>
        </Text>
        <Text size="sm">
          Unpaid last month: <b data-testid="influence-unpaid">{formatMoney(d.unpaid_cents)}</b>
        </Text>
        <Text size="sm">
          Lines lost to exposure this year: <b data-testid="influence-lost">{d.lost_this_year}</b>
        </Text>
      </Group>
      <Text size="xs" c="dimmed">
        Reach is an abstract level, bought monthly, with local police, customs, courts and politics
        where the organisation is present. It lowers specific odds; it can be exposed, and a new
        political cycle or an enforcement shock costs part of it.
      </Text>
      <DataTable
        table={table}
        label="Reach"
        rowTestId="reach-row"
        empty="Reach is bought only where the organisation is present."
      />
      {d.exposures.length > 0 && (
        <Stack gap={4}>
          <Title order={4}>Exposed</Title>
          <Table withTableBorder data-testid="reach-exposures">
            <Table.Tbody>
              {d.exposures.map((e) => (
                <Table.Tr key={`${e.month}-${e.plaza}-${e.institution}`}>
                  <Table.Td>{e.month}</Table.Td>
                  <Table.Td>{e.plaza}</Table.Td>
                  <Table.Td>{e.institution}</Table.Td>
                  <Table.Td>level {e.level}</Table.Td>
                  <Table.Td>
                    {e.revealed && (
                      <Badge color="red" variant="light">
                        It had been feeding the agency
                      </Badge>
                    )}
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Stack>
      )}
      {setting && (
        <SetTargetDialog
          slug={slug}
          line={setting}
          labels={d.level_labels}
          onClose={() => setSetting(null)}
        />
      )}
      {explained && (
        <ReachExplainDrawer slug={slug} line={explained} onClose={() => setExplained(null)} />
      )}
    </Stack>
  );
}
