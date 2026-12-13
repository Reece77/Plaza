// PL-M9d: the guided first year (TST M29's pattern), docked on the right of every in-game
// screen while it is on: the month's step, the screen to open, and Done, Skip and Turn off.
// A step whose check a shown value can tell is marked done by itself. State is in the profile.
import { Anchor, Button, Card, Group, Progress, Stack, Text, Title } from '@mantine/core';
import { Link } from 'react-router';
import { currentStep, useGuide, usePutGuide } from '../lib/presentation';

const SETTLED = new Set(['done', 'checked', 'skipped']);

export function GuidePanel({ slug }: { slug: string }) {
  const guide = useGuide(slug);
  const put = usePutGuide(slug);
  const g = guide.data;
  if (!g || !g.eligible || !g.on) return null;
  const step = currentStep(g);
  const settled = g.steps.filter((s) => SETTLED.has(s.state)).length;
  return (
    <Card withBorder padding="sm" data-testid="guide-panel">
      <Stack gap="xs">
        <Group justify="space-between">
          <Title order={5}>The first year</Title>
          <Text size="xs" c="dimmed">
            {settled} of {g.steps.length}
          </Text>
        </Group>
        <Progress value={(settled / Math.max(g.steps.length, 1)) * 100} size="xs" />
        {step === null ? (
          <Text size="sm">Every step is done. The guide can be turned off.</Text>
        ) : (
          <Stack gap={4} data-testid={`guide-step-${step.index}`}>
            <Text size="xs" c="dimmed">
              {step.date_label}
              {step.state === 'later' ? ' (coming up)' : ''}
            </Text>
            <Text fw={600} size="sm">
              {step.title}
            </Text>
            <Text size="sm">{step.text}</Text>
            <Anchor component={Link} to={step.path.replace(':slug', slug)} size="sm">
              Open the screen
            </Anchor>
            <Group gap="xs" mt={4}>
              <Button
                size="xs"
                onClick={() => put.mutate({ done: step.index })}
                data-testid="guide-done"
              >
                Done
              </Button>
              <Button
                size="xs"
                variant="default"
                onClick={() => put.mutate({ skip: step.index })}
                data-testid="guide-skip"
              >
                Skip
              </Button>
            </Group>
          </Stack>
        )}
        <Button
          size="xs"
          variant="subtle"
          color="gray"
          onClick={() => put.mutate({ off_for_good: true })}
          data-testid="guide-off"
        >
          Turn the guide off
        </Button>
      </Stack>
    </Card>
  );
}
