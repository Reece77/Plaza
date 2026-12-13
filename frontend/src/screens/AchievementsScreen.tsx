// PL-M9d: Achievements (TST M25's pattern): earned, locked and secret ("???"), kept in the
// player's profile across every game. Opening the screen marks the earned ones seen.
import { Anchor, Badge, Group, Stack, Table, Text, Title } from '@mantine/core';
import { useEffect } from 'react';
import { Link, useParams } from 'react-router';
import { LoadError, Loading } from '../core/components/ScreenState';
import { sortAchievements, useAchievements, useMarkSeen } from '../lib/presentation';

export function AchievementsScreen() {
  const { slug } = useParams();
  const rows = useAchievements();
  const seen = useMarkSeen();
  const unseen = (rows.data?.achievements ?? []).filter((a) => a.earned && !a.seen);
  const unseenKeys = unseen.map((a) => a.key).join(',');
  useEffect(() => {
    if (unseenKeys !== '') seen.mutate(unseenKeys.split(','));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [unseenKeys]);
  if (rows.isPending) return <Loading />;
  if (!rows.data) return <LoadError title="Achievements" error={rows.error} />;
  const all = sortAchievements(rows.data.achievements);
  const earned = all.filter((a) => a.earned).length;
  return (
    <Stack
      gap="md"
      maw={900}
      mx={slug ? undefined : 'auto'}
      mt={slug ? 0 : 40}
      data-testid="achievements-screen"
    >
      <Group justify="space-between">
        <Title order={2}>Achievements</Title>
        {!slug && (
          <Anchor component={Link} to="/">
            Main menu
          </Anchor>
        )}
      </Group>
      <Text size="sm" c="dimmed" data-testid="achievements-count">
        {earned} of {all.length} earned in profile {rows.data.profile}
      </Text>
      <Table striped withTableBorder fz="sm">
        <Table.Thead>
          <Table.Tr>
            <Table.Th>Achievement</Table.Th>
            <Table.Th>Earned</Table.Th>
            <Table.Th>Game month</Table.Th>
            <Table.Th>Save</Table.Th>
            <Table.Th>Start</Table.Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {all.map((a) => (
            <Table.Tr
              key={a.key}
              data-testid={`achievement-${a.key}`}
              style={{ opacity: a.earned ? 1 : 0.6 }}
            >
              <Table.Td>
                <Text fw={600} size="sm">
                  {a.title}
                </Text>
                <Text size="xs" c="dimmed">
                  {a.description}
                </Text>
              </Table.Td>
              <Table.Td>
                {a.earned ? (
                  <Badge color="accent">{a.real_date}</Badge>
                ) : (
                  <Badge color="gray">Locked</Badge>
                )}
              </Table.Td>
              <Table.Td>{a.date_label ?? ''}</Table.Td>
              <Table.Td>{a.save ?? ''}</Table.Td>
              <Table.Td>{a.start ?? ''}</Table.Td>
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </Stack>
  );
}
