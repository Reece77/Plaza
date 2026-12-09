// An event in the Inbox (PL-M8; after PT's InboxScreen event card): its words, and each response
// as a button with its described effects; an answered event shows the response taken. Words and
// effect lines come from the API; nothing is computed here.
import { Badge, Button, Card, Group, List, Stack, Text } from '@mantine/core';
import type { GameEventItem } from '../lib/api';
import { answeredLine, SEVERITY_COLOUR } from '../lib/events';

interface Props {
  event: GameEventItem;
  onAnswer?: (key: string) => void;
  busy?: boolean;
  keys?: boolean; // the A, B, C keys answer this one
}

export function EventCard({ event, onAnswer, busy = false, keys = false }: Props) {
  const open = event.status === 'open';
  return (
    <Card withBorder padding="sm" data-testid={`event-${event.id}`}>
      <Stack gap="xs">
        <Group justify="space-between">
          <Group gap="xs">
            <Badge color={SEVERITY_COLOUR[event.severity]} variant="light">
              {event.severity}
            </Badge>
            <Text fw={600}>{event.title}</Text>
          </Group>
          <Text size="xs" c="dimmed">
            {event.date_label}
          </Text>
        </Group>
        <Text size="sm">{event.body}</Text>
        {open ? (
          <Stack gap={6}>
            {event.choices.map((c) => (
              <Group key={c.key} gap="sm" align="flex-start" wrap="nowrap">
                <Button
                  size="xs"
                  variant={c.key === 'A' ? 'filled' : 'default'}
                  disabled={busy || !onAnswer}
                  onClick={() => onAnswer?.(c.key)}
                  data-testid={`answer-${event.id}-${c.key}`}
                >
                  {keys ? `${c.key}. ` : ''}
                  {c.label}
                </Button>
                <List size="xs" c="dimmed" spacing={0}>
                  {c.effects.map((line) => (
                    <List.Item key={line}>{line}</List.Item>
                  ))}
                </List>
              </Group>
            ))}
            {event.severity !== 'critical' && (
              <Text size="xs" c="dimmed">
                Unanswered at Continue, the first response is taken.
              </Text>
            )}
          </Stack>
        ) : (
          <Text size="sm" c="dimmed" data-testid={`chosen-${event.id}`}>
            {answeredLine(event)}
          </Text>
        )}
      </Stack>
    </Card>
  );
}
