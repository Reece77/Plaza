// Investigations (spec 13.3 and 17; ADR PL-0006; PL-M5b): the discovered cases, open ones
// grouped by stage (furthest first) with their odds range, whether the stage ends soon and the
// responses open now, then closed cases. A case the agency has not yet revealed is not listed.
// Every range and stage comes from the API; this screen computes nothing.
import { Alert, Badge, Button, Group, Stack, Text, Title } from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState } from 'react';
import { useParams } from 'react-router';
import { CaseExplainDrawer } from '../components/AgencyExplain';
import { DataTable } from '../components/DataTable';
import { LoadError, Loading } from '../core/components/ScreenState';
import { useCases, useEnforcementAction, type CaseRow } from '../lib/api';
import { kindLabel, outcomeLabel, responseLabel, stageLabel, stageRank } from '../lib/agency';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';

const helper = createColumnHelper<GameTableFeatures, CaseRow>();

interface Opened {
  id: number;
  title: string;
}

function CaseTable({
  slug,
  rows,
  closed,
  onExplain,
}: {
  slug: string;
  rows: CaseRow[];
  closed: boolean;
  onExplain: (o: Opened) => void;
}) {
  const act = useEnforcementAction(slug);
  const columns = useMemo(
    () =>
      helper.columns([
        helper.accessor('subject', { header: 'Subject' }),
        helper.accessor((r) => kindLabel(r.kind), { id: 'kind', header: 'Kind' }),
        helper.accessor((r) => stageRank(r.stage), {
          id: 'stage',
          header: 'Stage',
          cell: ({ row }) => stageLabel(row.original.stage),
        }),
        helper.accessor((r) => r.odds_low_pct, {
          id: 'odds',
          header: 'Odds',
          cell: ({ row }) => (
            <span className="tst-num" data-testid="case-odds">
              {row.original.odds_low_pct}–{row.original.odds_high_pct}%
            </span>
          ),
        }),
        helper.display({
          id: 'status',
          header: closed ? 'Outcome' : 'Warning',
          cell: ({ row }) =>
            closed ? (
              outcomeLabel(row.original.outcome)
            ) : (
              <Group gap={4}>
                {row.original.stage_ends_soon && (
                  <Badge color="orange" variant="light" data-testid="case-warned">
                    Stage ends soon
                  </Badge>
                )}
                {row.original.holds_leader && (
                  <Badge color="red" variant="light">
                    Holds the leader
                  </Badge>
                )}
              </Group>
            ),
        }),
        helper.display({
          id: 'actions',
          header: '',
          cell: ({ row }) => (
            <Group gap={4} wrap="nowrap">
              {!closed &&
                row.original.responses.map((r) => (
                  <Button
                    key={r}
                    size="compact-xs"
                    variant="light"
                    data-testid={`case-respond-${r}`}
                    loading={act.isPending}
                    onClick={() =>
                      act.mutate({
                        kind: 'respond_case',
                        case_id: row.original.id,
                        response: r as 'retain_counsel' | 'plead',
                      })
                    }
                  >
                    {responseLabel(r)}
                  </Button>
                ))}
              <Button
                size="compact-xs"
                variant="subtle"
                data-testid="case-explain"
                onClick={() =>
                  onExplain({ id: row.original.id, title: `Case: ${row.original.subject}` })
                }
              >
                Explain
              </Button>
            </Group>
          ),
        }),
      ]),
    [act, closed, onExplain],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: rows,
    getRowId: (r) => String(r.id),
    initialState: { sorting: [{ id: 'stage', desc: true }] },
  });
  return (
    <Stack gap={4}>
      <DataTable
        table={table}
        label={closed ? 'Closed cases' : 'Open cases'}
        rowTestId={closed ? 'case-closed-row' : 'case-row'}
        empty={closed ? 'None yet.' : 'No case has come to light.'}
      />
      {act.error && (
        <Alert color="red" variant="light" data-testid="case-action-error">
          {act.error.message}
        </Alert>
      )}
    </Stack>
  );
}

export function InvestigationsScreen() {
  const { slug = '' } = useParams();
  const cases = useCases(slug);
  const [opened, setOpened] = useState<Opened | null>(null);
  const onExplain = useMemo(() => (o: Opened) => setOpened(o), []);
  if (cases.isPending) return <Loading />;
  if (!cases.data) return <LoadError title="Investigations" error={cases.error} />;
  const c = cases.data;
  const open = c.cases.filter((r) => r.outcome === null);
  const closed = c.cases.filter((r) => r.outcome !== null);
  return (
    <Stack gap="md" data-testid="investigations-screen">
      <Title order={2}>Investigations</Title>
      <Group gap="xl">
        <Text size="sm">
          Open cases known: <b data-testid="cases-open">{c.summary.open}</b>
        </Text>
        <Text size="sm">Stages ending soon: {c.summary.warned}</Text>
        {c.summary.custody && (
          <Badge color="red" variant="light" data-testid="leader-custody">
            The leader is in custody
          </Badge>
        )}
      </Group>
      <Text size="xs" c="dimmed">
        Cases come to light as they progress; the agency may hold others you do not know of. Odds
        are a range that always contains the truth.
      </Text>
      <Title order={4}>Open</Title>
      <CaseTable slug={slug} rows={open} closed={false} onExplain={onExplain} />
      <Title order={4}>Closed</Title>
      <CaseTable slug={slug} rows={closed} closed onExplain={onExplain} />
      {opened && (
        <CaseExplainDrawer
          slug={slug}
          caseId={opened.id}
          title={opened.title}
          onClose={() => setOpened(null)}
        />
      )}
    </Stack>
  );
}
