// PL-M18: the Family screen (spec 17; ADR PL-0021). The partner and the relationship, family
// time, adult heirs (bring in, readiness band, revealed leadership) and the outcome lines. It
// shows adults only and never a draw or a hidden value: everything comes from the API.
import { Button, Card, Group, NumberInput, Stack, Text, Title } from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { LoadError, Loading } from '../core/components/ScreenState';
import { useFamily, useLeaderAction, type Heir } from '../lib/api';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';

const helper = createColumnHelper<GameTableFeatures, Heir>();

function BringIn({ slug, heir }: { slug: string; heir: Heir }) {
  const act = useLeaderAction(slug);
  if (heir.person_id !== null) return <Text size="sm">Joined {heir.joined}</Text>;
  return (
    <Button
      size="xs"
      onClick={() => act.mutate({ kind: 'bring_in_heir', heir_index: heir.index })}
      loading={act.isPending}
      data-testid={`bring-in-${heir.index}`}
    >
      Bring in
    </Button>
  );
}

export function FamilyScreen() {
  const { slug = '' } = useParams();
  const family = useFamily(slug);
  const act = useLeaderAction(slug);
  const columns = helper.columns([
    helper.accessor('name', { header: 'Heir' }),
    helper.accessor('age', { header: 'Age', sortFn: 'basic' }),
    helper.accessor((h) => `${h.leadership_lo}-${h.leadership_hi}`, {
      id: 'leadership',
      header: 'Leadership',
    }),
    helper.accessor('readiness_label', { header: 'Readiness' }),
    helper.accessor((h) => h.own_way_by ?? '', { id: 'own_way', header: 'Goes own way by' }),
    helper.display({
      id: 'act',
      header: '',
      cell: (c) => <BringIn slug={slug} heir={c.row.original} />,
    }),
  ]);
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: family.data?.heirs ?? [],
    getRowId: (h) => String(h.index),
  });
  if (family.isPending) return <Loading />;
  if (!family.data) return <LoadError title="Family" error={family.error} />;
  const f = family.data;
  if (!f.active) {
    return (
      <Stack gap="md" data-testid="family-screen">
        <Title order={2}>Family</Title>
        <Text c="dimmed" data-testid="no-family">
          {f.setting === 'none'
            ? 'The leader has no family in this game.'
            : 'The family left play with the last leader.'}
        </Text>
      </Stack>
    );
  }
  return (
    <Stack gap="md" data-testid="family-screen">
      <Title order={2}>The family of {f.head_name}</Title>
      <Card withBorder padding="sm" data-testid="partner">
        <Title order={4} mb="xs">
          Partner
        </Title>
        {f.partner ? (
          <Stack gap={4}>
            <Text size="sm">
              {f.partner.name}, {f.partner.age}, since {f.partner.since}
            </Text>
            <Text size="sm" data-testid="relationship">
              Relationship {f.partner.relationship} of 100 ({f.relationship_trend > 0 ? '+' : ''}
              {f.relationship_trend.toFixed(1)} a month at this family time)
            </Text>
            <Group gap="sm" align="end">
              <NumberInput
                label="Family time (energy a month)"
                min={0}
                max={f.family_time_max}
                value={f.family_time}
                onChange={(v) =>
                  typeof v === 'number' && act.mutate({ kind: 'set_family_time', points: v })
                }
                w={220}
                data-testid="family-time"
              />
            </Group>
          </Stack>
        ) : (
          <Text size="sm" c="dimmed">
            No partner now{f.former_partners ? `; ${f.former_partners} former` : ''}.
          </Text>
        )}
        {act.error && (
          <Text c="red" role="alert">
            {act.error.message}
          </Text>
        )}
      </Card>
      <Title order={4}>Adult heirs</Title>
      <DataTable table={table} label="Adult heirs" rowTestId="heir-row" empty="No adult heir." />
      <Card withBorder padding="sm" data-testid="family-lines">
        <Title order={4} mb="xs">
          Reports
        </Title>
        {f.lines.length === 0 ? (
          <Text size="sm" c="dimmed">
            Nothing reported yet.
          </Text>
        ) : (
          <Stack gap={2}>
            {f.lines.map((l, i) => (
              <Text size="sm" key={`${l.month}-${i}`}>
                {l.month}: {l.text}
              </Text>
            ))}
          </Stack>
        )}
      </Card>
    </Stack>
  );
}
