import { Text, Title } from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { Link, useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { StrainMeter } from '../components/StrainMeter';
import { AttributeRange } from '../core/components/AttributeRange';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoney } from '../core/lib/format';
import { usePeople, type MemberSummary } from '../lib/api';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';

// People (spec 17; PL-M1a): the organisation's members as it knows them. Ranges come from the
// API; nothing hidden reaches this screen (SC-0008).

const helper = createColumnHelper<GameTableFeatures, MemberSummary>();

function columns(slug: string) {
  return helper.columns([
    helper.accessor((m) => `${m.last_name}, ${m.first_name}`, {
      id: 'name',
      header: 'Name',
      sortFn: 'alphanumeric',
      cell: (c) => (
        <Link to={`/game/${slug}/people/${c.row.original.id}`} data-testid="person-link">
          {c.row.original.first_name} {c.row.original.last_name}
        </Link>
      ),
    }),
    helper.accessor('role_label', { header: 'Role', sortFn: 'alphanumeric' }),
    helper.accessor('rank_label', { header: 'Rank', sortFn: 'alphanumeric' }),
    helper.accessor('age', {
      header: 'Age',
      sortFn: 'basic',
      cell: (c) => <span className="tst-num">{c.getValue()}</span>,
    }),
    helper.accessor('rating', {
      header: 'Rating',
      sortFn: 'basic',
      cell: (c) => <span className="tst-num">{c.getValue().toFixed(1)}</span>,
    }),
    helper.accessor((m) => m.loyalty.lo + m.loyalty.hi, {
      id: 'loyalty',
      header: 'Loyalty',
      sortFn: 'basic',
      cell: (c) => <AttributeRange range={c.row.original.loyalty} label="Loyalty" />,
    }),
    helper.accessor((m) => m.ambition.lo + m.ambition.hi, {
      id: 'ambition',
      header: 'Ambition',
      sortFn: 'basic',
      cell: (c) => <AttributeRange range={c.row.original.ambition} label="Ambition" />,
    }),
    helper.accessor('pay_monthly_cents', {
      header: 'Pay a month',
      sortFn: 'basic',
      cell: (c) => <span className="tst-num">{formatMoney(c.getValue())}</span>,
    }),
    helper.accessor((m) => m.morale_band ?? '', {
      id: 'morale',
      header: 'Morale',
      sortFn: 'alphanumeric',
      cell: (c) => <span data-testid="morale-band">{c.row.original.morale_band ?? '—'}</span>,
    }),
    helper.accessor('strain', {
      header: 'Strain',
      sortFn: 'basic',
      cell: (c) => <StrainMeter strain={c.getValue()} burntOut={c.row.original.burnt_out} />,
    }),
  ]);
}

export function PeopleScreen() {
  const { slug = '' } = useParams();
  const people = usePeople(slug);
  const table = useTable({
    features: gameTableFeatures,
    columns: columns(slug),
    data: people.data ?? [],
  });
  if (people.isPending) return <Loading />;
  if (!people.data) return <LoadError title="People" error={people.error} />;
  return (
    <>
      <Title order={2} mb="xs">
        People
      </Title>
      <Text c="dimmed" size="sm" mb="md" data-testid="people-count">
        {people.data.length} members. Attributes are shown as the ranges the organisation knows.
      </Text>
      <DataTable table={table} label="Members" rowTestId="person-row" />
    </>
  );
}
