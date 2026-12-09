// PL-M7b: every war, the player's first, as a table (the Rivals page and the Wars screen). Each
// row opens the war panel. From the API only.
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo } from 'react';
import { Link } from 'react-router';
import { type War } from '../lib/api';
import { intensityLabel, warStatus } from '../lib/conflict';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';
import { DataTable } from './DataTable';

const helper = createColumnHelper<GameTableFeatures, War>();

function columns(slug: string) {
  return helper.columns([
    helper.accessor((w) => `${w.attacker.name} – ${w.defender.name}`, {
      id: 'sides',
      header: 'War',
      sortFn: 'alphanumeric',
      cell: (c) => (
        <Link to={`/game/${slug}/wars/${c.row.original.id}`} data-testid="war-link">
          {c.row.original.attacker.name} against {c.row.original.defender.name}
        </Link>
      ),
    }),
    helper.accessor((w) => w.fronts.map((f) => f.plaza).join(', '), {
      id: 'plazas',
      header: 'Plazas',
    }),
    helper.accessor((w) => w.player_role, {
      id: 'role',
      header: 'Our part',
      cell: (c) => (c.getValue() === 'none' ? '—' : c.getValue()),
    }),
    helper.accessor((w) => intensityLabel(w.attacker.intensity), {
      id: 'attacker_intensity',
      header: 'Attacker at',
    }),
    helper.accessor((w) => intensityLabel(w.defender.intensity), {
      id: 'defender_intensity',
      header: 'Defender at',
    }),
    helper.accessor('months', { header: 'Months' }),
    helper.accessor((w) => warStatus(w.status, w.end_reason), {
      id: 'status',
      header: 'Status',
      cell: (c) => <span data-testid="war-status">{c.getValue()}</span>,
    }),
  ]);
}

export function WarsTable({ slug, wars, label }: { slug: string; wars: War[]; label: string }) {
  const cols = useMemo(() => columns(slug), [slug]);
  const sorted = useMemo(
    () =>
      [...wars].sort(
        (a, b) =>
          Number(a.status !== 'active') - Number(b.status !== 'active') ||
          Number(a.player_role === 'none') - Number(b.player_role === 'none') ||
          b.id - a.id,
      ),
    [wars],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns: cols,
    data: sorted,
    getRowId: (w) => String(w.id),
  });
  return <DataTable table={table} label={label} rowTestId="war-row" />;
}
