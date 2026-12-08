// World news (spec 17; PL-M7a): the organisations' moves and what happened to them, newest
// first, filterable by organisation and by kind. Outcomes only (ADR PL-0008); from the API.
import { Group, Select, Stack, Text, Title } from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState } from 'react';
import { useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { LoadError, Loading } from '../core/components/ScreenState';
import { useRivals, useWorldNews, type NewsItem } from '../lib/api';
import { ACTIONS, actionLabel } from '../lib/rivals';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';

const helper = createColumnHelper<GameTableFeatures, NewsItem>();

const COLUMNS = helper.columns([
  helper.accessor('turn', {
    header: 'Date',
    sortFn: 'basic',
    cell: (c) => <span className="tst-num">{c.row.original.date_label}</span>,
  }),
  helper.accessor((n) => actionLabel(n.action), { id: 'kind', header: 'Kind' }),
  helper.accessor('line', { header: 'News' }),
]);

export function NewsScreen() {
  const { slug = '' } = useParams();
  const [org, setOrg] = useState<string | null>(null);
  const [action, setAction] = useState<string | null>(null);
  const news = useWorldNews(slug, org === null ? null : Number(org), action);
  const rivals = useRivals(slug);
  const orgs = useMemo(
    () => (rivals.data?.rivals ?? []).map((r) => ({ value: String(r.id), label: r.name })),
    [rivals.data],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns: COLUMNS,
    data: news.data?.news ?? [],
    getRowId: (n) => String(n.id),
    initialState: { sorting: [{ id: 'turn', desc: true }] },
  });
  if (news.isPending && !news.data) return <Loading />;
  if (!news.data) return <LoadError title="World news" error={news.error} />;
  return (
    <Stack gap="md" data-testid="news-screen">
      <Title order={2}>World news</Title>
      <Group gap="sm">
        <Select
          label="Organisation"
          placeholder="All"
          clearable
          data={orgs}
          value={org}
          onChange={setOrg}
          data-testid="news-org"
        />
        <Select
          label="Kind"
          placeholder="All"
          clearable
          data={ACTIONS.map((a) => ({ value: a, label: actionLabel(a) }))}
          value={action}
          onChange={setAction}
          data-testid="news-kind"
        />
      </Group>
      <Text size="xs" c="dimmed">
        Rivals decide in December; raids and verdicts are reported as they happen.
      </Text>
      <DataTable table={table} label="World news" rowTestId="news-row" empty="No news yet." />
    </Stack>
  );
}
