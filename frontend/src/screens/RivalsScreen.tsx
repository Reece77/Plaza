// Rivals (spec 17; PL-M7a): every rival organisation with its leader, kind, personality, size
// and strength as bands, the plazas it holds and claims, its products and its last moves. Each
// name opens the organisation's page. Bands and ranges come from the API; nothing is computed.
import { Badge, Button, Group, Stack, Text, Title } from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo } from 'react';
import { Link, useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { WarsTable } from '../components/WarsTable';
import { LoadError, Loading } from '../core/components/ScreenState';
import {
  useAlliances,
  useConflictAction,
  useMap,
  useRivals,
  useWars,
  type RivalRow,
} from '../lib/api';
import { kindLabel, sizeRank, strengthLabel, strengthRank } from '../lib/rivals';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';

const helper = createColumnHelper<GameTableFeatures, RivalRow>();

function columns(slug: string, names: ReadonlyMap<number, string>) {
  const plazas = (ids: number[]) => ids.map((i) => names.get(i) ?? String(i)).join(', ');
  return helper.columns([
    helper.accessor('name', {
      header: 'Organisation',
      sortFn: 'alphanumeric',
      cell: (c) => (
        <Link to={`/game/${slug}/rivals/${c.row.original.id}`} data-testid="rival-link">
          {c.row.original.name}
        </Link>
      ),
    }),
    helper.accessor('leader', { header: 'Leader', sortFn: 'alphanumeric' }),
    helper.accessor((r) => kindLabel(r.kind), { id: 'kind', header: 'Kind' }),
    helper.accessor('personality', { header: 'Personality', sortFn: 'alphanumeric' }),
    helper.accessor((r) => sizeRank(r.size_band), {
      id: 'size',
      header: 'Size',
      cell: (c) => c.row.original.size_band,
    }),
    helper.accessor((r) => strengthRank(r.strength.low, r.strength.high), {
      id: 'strength',
      header: 'Strength',
      cell: (c) => (
        <span data-testid="rival-strength">
          {strengthLabel(c.row.original.strength.low, c.row.original.strength.high)}
        </span>
      ),
    }),
    helper.accessor((r) => r.plazas.length, {
      id: 'plazas',
      header: 'Plazas',
      cell: (c) => (
        <span title={plazas(c.row.original.plazas)}>
          {plazas(c.row.original.plazas) || '—'}
          {c.row.original.claims.length > 0 && (
            <Text span size="xs" c="dimmed">
              {' '}
              (claims {plazas(c.row.original.claims)})
            </Text>
          )}
        </span>
      ),
    }),
    helper.accessor((r) => r.products.join(', '), { id: 'products', header: 'Products' }),
    helper.accessor((r) => r.last_moves[0]?.line ?? '', {
      id: 'last',
      header: 'Last move',
      cell: (c) => {
        const m = c.row.original.last_moves[0];
        return m ? `${m.date_label}: ${m.line}` : '—';
      },
    }),
    helper.accessor('status', {
      header: 'Status',
      cell: (c) =>
        c.getValue() === 'active' ? (
          'Active'
        ) : (
          <Badge color="gray" variant="light">
            Collapsed
          </Badge>
        ),
    }),
  ]);
}

export function RivalsScreen() {
  const { slug = '' } = useParams();
  const rivals = useRivals(slug);
  const map = useMap(slug);
  const wars = useWars(slug); // PL-M7b
  const alliances = useAlliances(slug);
  const act = useConflictAction(slug);
  const names = useMemo(
    () => new Map((map.data?.plazas ?? []).map((p) => [p.id, p.name] as const)),
    [map.data],
  );
  const cols = useMemo(() => columns(slug, names), [slug, names]);
  const table = useTable({
    features: gameTableFeatures,
    columns: cols,
    data: rivals.data?.rivals ?? [],
    getRowId: (r) => String(r.id),
  });
  if (rivals.isPending) return <Loading />;
  if (!rivals.data) return <LoadError title="Rivals" error={rivals.error} />;
  return (
    <Stack gap="md" data-testid="rivals-screen">
      <Title order={2}>Rivals</Title>
      <Text size="xs" c="dimmed">
        What is known of the other organisations: size and strength are bands, and strength is a
        range until more is learned of them.
      </Text>
      <DataTable table={table} label="Rival organisations" rowTestId="rival-row" />
      <Title order={4}>Wars</Title>
      {(wars.data?.wars.length ?? 0) === 0 ? (
        <Text size="sm">No war has been fought.</Text>
      ) : (
        <WarsTable slug={slug} wars={wars.data?.wars ?? []} label="Wars" />
      )}
      <Title order={4}>Alliances</Title>
      {(alliances.data?.alliances.length ?? 0) === 0 && <Text size="sm">None.</Text>}
      {alliances.data?.alliances.map((a) => (
        <Group key={a.id} gap="sm" data-testid="alliance-row">
          <Text size="sm">
            {a.a} and {a.b}, since {a.since_label}
          </Text>
          {(a.a_id === 1 || a.b_id === 1) &&
            (a.break_pending ? (
              <Badge variant="light" color="yellow">
                Before the council
              </Badge>
            ) : (
              <Button
                size="compact-xs"
                variant="subtle"
                color="red"
                data-testid="alliance-break"
                onClick={() => act.mutate({ kind: 'break_alliance', alliance_id: a.id })}
              >
                Break
              </Button>
            ))}
        </Group>
      ))}
      {act.data?.messages.map((m, i) => (
        <Text key={i} size="sm" data-testid="conflict-message">
          {m}
        </Text>
      ))}
      {act.error && (
        <Text c="red" size="sm">
          {act.error.message}
        </Text>
      )}
    </Stack>
  );
}
