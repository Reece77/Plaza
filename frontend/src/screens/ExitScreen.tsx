// PL-M19: the lawful exit's own result screen (ADR PL-0018): the businesses kept, the wealth
// retained, what was left behind, the attempts it took and the score. All from the API.
import { Card, Group, List, Stack, Table, Text, Title } from '@mantine/core';
import { useParams } from 'react-router';
import { ScoreCard } from '../components/ScoreCard';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoney } from '../core/lib/format';
import { useExitResult } from '../lib/api';
import { legitimacyValue } from '../lib/legitimacy';

export function ExitScreen() {
  const { slug = '' } = useParams();
  const result = useExitResult(slug);
  if (result.isPending) return <Loading />;
  if (!result.data) {
    return (
      <Stack gap="md" data-testid="exit-screen">
        <Title order={2}>The exit</Title>
        {result.error && 'code' in result.error && result.error.code === 'no_result_yet' ? (
          <Text c="dimmed">This page opens when the organisation makes a lawful exit.</Text>
        ) : (
          <LoadError title="The exit" error={result.error} />
        )}
      </Stack>
    );
  }
  const r = result.data;
  return (
    <Stack gap="md" data-testid="exit-screen">
      <Title order={2}>A lawful exit</Title>
      <Text data-testid="exit-end">
        In {r.date_label} the review ended with every condition met. The lawful group, founded in{' '}
        {r.founded_label}, is what the leader keeps.
      </Text>
      <Card withBorder padding="sm">
        <Group justify="space-between" mb="xs">
          <Title order={4}>Clean wealth retained</Title>
          <Text fw={700} size="lg" className="tst-num" data-testid="exit-retained">
            {formatMoney(r.wealth_retained_cents)}
          </Text>
        </Group>
        <Text size="sm">
          Businesses {formatMoney(r.group_value_cents)}, clean cash{' '}
          {formatMoney(r.clean_cash_cents)}, the leader&apos;s account{' '}
          {formatMoney(r.leader_account_cents)}.
        </Text>
        <Table mt="xs">
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Business</Table.Th>
              <Table.Th>Plaza</Table.Th>
              <Table.Th>Level</Table.Th>
              <Table.Th>Clean record</Table.Th>
              <Table.Th>Value</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {r.businesses.map((b) => (
              <Table.Tr key={b.front_id} data-testid="exit-business">
                <Table.Td>{b.type_name}</Table.Td>
                <Table.Td>{b.plaza}</Table.Td>
                <Table.Td>{b.level}</Table.Td>
                <Table.Td>{legitimacyValue(b.clean_months, 'months')}</Table.Td>
                <Table.Td className="tst-num">{formatMoney(b.value_cents)}</Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </Card>
      <Card withBorder padding="sm">
        <Title order={4} mb="xs">
          Left behind
        </Title>
        <List size="sm" data-testid="exit-left-behind">
          {r.left_behind.map((l) => (
            <List.Item key={l.label}>
              {l.label}: {legitimacyValue(l.value, l.unit)}
            </List.Item>
          ))}
        </List>
      </Card>
      {r.attempts.length > 1 && (
        <Card withBorder padding="sm">
          <Title order={4} mb="xs">
            The attempts
          </Title>
          <List size="sm">
            {r.attempts.map((a) => (
              <List.Item key={`${a.started}-${a.ended}`}>
                {a.started} to {a.ended}: {a.outcome}
                {a.causes.length > 0 && ` (${a.causes.join('; ')})`}
              </List.Item>
            ))}
          </List>
        </Card>
      )}
      <ScoreCard score={r.score} />
    </Stack>
  );
}
