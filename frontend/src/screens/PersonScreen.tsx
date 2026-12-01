import { Anchor, Badge, Card, Group, SimpleGrid, Stack, Table, Text, Title } from '@mantine/core';
import { Link, useParams } from 'react-router';
import { StrainMeter } from '../components/StrainMeter';
import { AttributeRange } from '../core/components/AttributeRange';
import { LoadError, Loading } from '../core/components/ScreenState';
import { byStrength } from '../core/lib/attr';
import { usePerson, type AttrRange } from '../lib/api';

// Person (spec 17; PL-M1a): one member as the organisation knows them. Attributes are
// revealed ranges; potential is a phrase. Nothing hidden reaches this screen (SC-0008).

const GROUPS: readonly { key: string; label: string }[] = [
  { key: 'operations', label: 'Operations' },
  { key: 'discretion', label: 'Discretion' },
  { key: 'leadership', label: 'Leadership' },
  { key: 'personality', label: 'Personality' },
];

function AttrTable({ title, rows }: { title: string; rows: readonly AttrRange[] }) {
  return (
    <Card withBorder padding="sm">
      <Text fw={600} size="sm" mb={4}>
        {title}
      </Text>
      <Table withRowBorders={false} verticalSpacing={2} aria-label={title}>
        <Table.Tbody>
          {rows.map((r) => (
            <Table.Tr key={r.key} data-testid={`attr-${r.key}`}>
              <Table.Td>{r.label}</Table.Td>
              <Table.Td ta="right">
                <AttributeRange range={r} label={r.label} />
              </Table.Td>
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </Card>
  );
}

export function PersonScreen() {
  const { slug = '', personId = '' } = useParams();
  const person = usePerson(slug, Number(personId));
  if (person.isPending) return <Loading />;
  if (!person.data) return <LoadError title="Person" error={person.error} />;
  const p = person.data;
  const s = p.summary;
  const all = [...p.skills, ...p.personality];
  const top = [...p.skills].sort(byStrength).slice(0, 3);
  return (
    <Stack gap="md">
      <Anchor component={Link} to={`/game/${slug}/people`} size="sm">
        ← People
      </Anchor>
      <Group justify="space-between" align="flex-start">
        <div>
          <Title order={2} data-testid="person-name">
            {s.first_name} {s.last_name}
          </Title>
          <Text c="dimmed">
            {s.role_label} · {s.rank_label} · age {s.age} · since {s.start_date_label}
          </Text>
        </div>
        <Group>
          {s.is_leader && <Badge>Leader</Badge>}
          <StrainMeter strain={s.strain} burntOut={s.burnt_out} />
        </Group>
      </Group>
      <Group gap="xl">
        <Text size="sm">
          Potential: <b data-testid="potential">{p.potential}</b>
        </Text>
        <Text size="sm">Rating: {s.rating.toFixed(1)}</Text>
        <Text size="sm">Strongest: {top.map((r) => r.label).join(', ')}</Text>
      </Group>
      <SimpleGrid cols={{ base: 1, sm: 2, lg: 4 }}>
        {GROUPS.map((g) => (
          <AttrTable key={g.key} title={g.label} rows={all.filter((r) => r.group === g.key)} />
        ))}
      </SimpleGrid>
      <Card withBorder padding="sm">
        <Text fw={600} size="sm" mb={4}>
          Profile
        </Text>
        {p.work_style ? (
          <Text size="sm">
            Work style: {p.work_style}. Interests: {p.interests.join(', ')}.
          </Text>
        ) : (
          <Text size="sm" c="dimmed" data-testid="profile-unknown">
            Not yet known.
          </Text>
        )}
        {p.revealed_tags.length > 0 && (
          <Group gap={4} mt={4}>
            {p.revealed_tags.map((t) => (
              <Badge key={t} variant="light">
                {t}
              </Badge>
            ))}
          </Group>
        )}
      </Card>
    </Stack>
  );
}
