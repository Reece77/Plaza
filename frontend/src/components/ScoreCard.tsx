// PL-M19: the campaign's score by part, on the end screens. The API gives every part's points,
// cap and quantity, and the total; nothing is computed here.
import { Card, Group, Table, Text, Title } from '@mantine/core';
import type { ScoreData } from '../lib/api';
import { legitimacyValue } from '../lib/legitimacy';

export function ScoreCard({ score }: { score: ScoreData }) {
  return (
    <Card withBorder padding="sm" data-testid="score-card">
      <Group justify="space-between" mb="xs">
        <Title order={4}>Score</Title>
        <Text fw={700} size="lg" className="tst-num" data-testid="score-total">
          {score.total}
        </Text>
      </Group>
      <Table>
        <Table.Tbody>
          {score.lines.map((l) => (
            <Table.Tr key={l.key} data-testid="score-line">
              <Table.Td>{l.label}</Table.Td>
              <Table.Td className="tst-num">{legitimacyValue(l.value, l.unit)}</Table.Td>
              <Table.Td className="tst-num">
                {l.points} of {l.cap}
              </Table.Td>
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </Card>
  );
}
