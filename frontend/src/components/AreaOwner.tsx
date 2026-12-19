// PL-M17: "Run by X · Take back" over a screen whose area an owner runs (TST's header). Shows
// nothing while the player runs the area. The owner and the area come from the API.
import { Alert, Anchor, Button, Group, Text } from '@mantine/core';
import { Link } from 'react-router';
import { useAutomation, useAutomationAction } from '../lib/api';
import { areaOf, runByLabel } from '../lib/automation';

export function AreaOwner({ slug, area }: { slug: string; area: string }) {
  const automation = useAutomation(slug);
  const act = useAutomationAction(slug);
  const found = areaOf(automation.data, area);
  const label = runByLabel(found);
  if (!found || label === null) return null;
  return (
    <Alert color="blue" variant="light" py={6} mb="sm" data-testid={`area-owner-${area}`}>
      <Group justify="space-between" gap="xs">
        <Text size="sm">
          {found.label}: {label}.{' '}
          <Anchor component={Link} to={`/game/${slug}/automation`} size="sm">
            Automation
          </Anchor>
        </Text>
        <Button
          size="compact-xs"
          variant="light"
          loading={act.isPending}
          data-testid={`take-back-${area}`}
          onClick={() => act.mutate({ kind: 'set_area_owner', area, owner_id: null })}
        >
          Take back
        </Button>
      </Group>
    </Alert>
  );
}
