// PL-M18: the Council screen's succession panel (spec 17; ADR PL-0021 section 7). The members the
// council would weigh if the leader were lost now, heirs marked, with their shown ratings, as
// the API gives them.
import { Badge, Card, Table, Text, Title } from '@mantine/core';
import { useSuccession } from '../lib/api';

export function SuccessionPanel({ slug }: { slug: string }) {
  const s = useSuccession(slug);
  if (!s.data) return null;
  return (
    <Card withBorder padding="sm" data-testid="succession-panel">
      <Title order={4} mb="xs">
        Succession
      </Title>
      <Text size="xs" c="dimmed" mb="xs">
        {s.data.basis === 'holders'
          ? 'If the leader were lost now, the seated holders would choose among these.'
          : 'With no seated holder, the best-rated member of holder rank would lead.'}
      </Text>
      {s.data.candidates.length === 0 ? (
        <Text size="sm" c="red">
          Nobody could succeed: the organisation would fall with its leader.
        </Text>
      ) : (
        <Table>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Candidate</Table.Th>
              <Table.Th>Rank</Table.Th>
              <Table.Th>Rating</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {s.data.candidates.map((c) => (
              <Table.Tr key={c.person_id} data-testid="succession-row">
                <Table.Td>
                  {c.name} {c.heir && <Badge size="xs">Heir</Badge>}{' '}
                  {c.holder && (
                    <Badge size="xs" variant="outline">
                      Holder
                    </Badge>
                  )}
                </Table.Td>
                <Table.Td>{c.rank}</Table.Td>
                <Table.Td className="tst-num">{c.rating.toFixed(1)}</Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      )}
    </Card>
  );
}
