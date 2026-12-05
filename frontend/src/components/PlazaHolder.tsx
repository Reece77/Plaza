// PL-M6: a held plaza's holder in the Territory panel: who runs it for the organisation (or that
// the leader runs it directly, and whether that costs control), with appoint and remove for the
// leader. The lists and the refusals come from the API.
import { Alert, Button, Group, Select, Stack, Text } from '@mantine/core';
import { useState } from 'react';
import { Link } from 'react-router';
import { useCouncil, useCouncilAction, type MapPlaza } from '../lib/api';

export function PlazaHolder({ slug, plaza }: { slug: string; plaza: MapPlaza }) {
  const council = useCouncil(slug);
  const action = useCouncilAction(slug);
  const [person, setPerson] = useState<string | null>(null);
  const c = council.data;
  const leader = c?.standing === 'leader';
  const appointable = c?.appointable_plazas.some((p) => p.id === plaza.id) ?? false;
  const eligible = c?.eligible_holders ?? [];
  const chosen = person && eligible.some((p) => String(p.id) === person) ? person : null;
  return (
    <Stack gap={4} data-testid="plaza-holder-panel">
      {plaza.holder_id !== null ? (
        <Group justify="space-between" wrap="nowrap">
          <Text size="sm" data-testid="plaza-holder-name">
            Held for you by{' '}
            <Link to={`/game/${slug}/people/${plaza.holder_id}`}>{plaza.holder_name}</Link>
          </Text>
          {leader && (
            <Button
              size="compact-xs"
              variant="subtle"
              color="red"
              disabled={action.isPending}
              onClick={() => action.mutate({ kind: 'remove_holder', plaza_id: plaza.id })}
              data-testid="plaza-holder-remove"
            >
              Remove
            </Button>
          )}
        </Group>
      ) : (
        <Text size="sm" data-testid="plaza-holder-name">
          Run by the leader directly
        </Text>
      )}
      {plaza.no_holder_penalty && (
        <Text size="xs" c="orange" data-testid="plaza-no-holder-penalty">
          The leader holds too many plazas directly: this one loses control each month until it has
          a holder. See its control Explain.
        </Text>
      )}
      {leader && appointable && plaza.holder_id === null && (
        <Group align="flex-end" wrap="nowrap">
          <Select
            size="xs"
            label="Appoint a holder"
            data={eligible.map((p) => ({ value: String(p.id), label: p.name }))}
            value={chosen}
            onChange={setPerson}
            placeholder={eligible.length ? 'A lieutenant' : 'No lieutenant is free'}
            allowDeselect={false}
            data-testid="plaza-holder-pick"
          />
          <Button
            size="xs"
            disabled={action.isPending || !chosen}
            onClick={() =>
              chosen &&
              action.mutate({
                kind: 'appoint_holder',
                plaza_id: plaza.id,
                person_id: Number(chosen),
              })
            }
            data-testid="plaza-holder-appoint"
          >
            Appoint
          </Button>
        </Group>
      )}
      {action.error && (
        <Alert color="red" p="xs" data-testid="plaza-holder-error">
          {action.error.message}
        </Alert>
      )}
    </Stack>
  );
}
