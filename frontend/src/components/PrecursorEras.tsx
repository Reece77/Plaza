// PL-M12: a precursor's era (Unlisted, Listed, Tightened), the controls announced on it and its
// values against their base; and the substitution race, each product's families with where you
// stand, when each opens to everyone and who was first through. The API decides every state and
// label; a rival's research never reaches the page.
import { Anchor, Badge, Card, Drawer, Group, Stack, Text } from '@mantine/core';
import { useState } from 'react';
import { Link } from 'react-router';
import { formatMoney } from '../core/lib/format';
import { usePrecursorExplain, type SupplyChain } from '../lib/api';
import {
  ERA_COLOUR,
  ERA_LABEL,
  RACE_COLOUR,
  RACE_LABEL,
  controlEffect,
  firstLine,
} from '../lib/eras';
import { ExplainButton, SupplyExplainBody } from './SupplyExplain';

type InputNode = SupplyChain['nodes'][number];
type Era = NonNullable<InputNode['era']>;

export function PrecursorExplainDrawer({
  slug,
  node,
  title,
  onClose,
}: {
  slug: string;
  node: string;
  title: string;
  onClose: () => void;
}) {
  const explain = usePrecursorExplain(slug, node);
  return (
    <Drawer opened onClose={onClose} position="right" title={title}>
      {explain.isPending && <Text size="sm">Loading…</Text>}
      <Stack gap="lg">
        {explain.data?.map((x) => (
          <SupplyExplainBody key={x.kind} data={x} />
        ))}
      </Stack>
      {explain.error && <Text c="red">{explain.error.message}</Text>}
    </Drawer>
  );
}

export function NodeEra({ slug, node, era }: { slug: string; node: InputNode; era: Era }) {
  const [open, setOpen] = useState(false);
  const base = `Base: ${formatMoney(era.base_cost_cents)} a unit, risk ${Math.round(
    era.base_risk_bp / 100,
  )}%, tracking ${era.base_tracking}`;
  return (
    <Stack gap={4} mt="sm" data-testid="node-era">
      <Group justify="space-between">
        <Group gap="xs">
          <Text size="sm" fw={600}>
            Era
          </Text>
          <Badge variant="light" color={ERA_COLOUR[era.era]} data-testid="era-badge">
            {ERA_LABEL[era.era]}
          </Badge>
        </Group>
        <ExplainButton label={node.name} onClick={() => setOpen(true)} testId="explain-precursor" />
      </Group>
      <Text size="xs" c="dimmed" data-testid="era-base">
        {base}
      </Text>
      {era.controls.length === 0 && (
        <Text size="xs" c="dimmed">
          No control has been announced on it.
        </Text>
      )}
      {era.controls.map((c) => (
        <Stack key={`${c.title}-${c.lands_label}`} gap={0} data-testid="era-control">
          <Group gap="xs" wrap="nowrap">
            <Text size="sm">
              {c.in_force ? `In force ${c.lands_label}` : `Lands ${c.lands_label}`}
            </Text>
            {c.generated && (
              <Badge size="xs" variant="outline" color="gray">
                Generated
              </Badge>
            )}
          </Group>
          <Text size="xs">{c.title}</Text>
          <Text size="xs" c="dimmed">
            {controlEffect(c)}
          </Text>
        </Stack>
      ))}
      {open && (
        <PrecursorExplainDrawer
          slug={slug}
          node={node.key}
          title={`Explain: ${node.name}`}
          onClose={() => setOpen(false)}
        />
      )}
    </Stack>
  );
}

export function SubstitutionRace({ slug, race }: { slug: string; race: SupplyChain['race'] }) {
  const [explain, setExplain] = useState<{ key: string; name: string } | null>(null);
  return (
    <Card withBorder data-testid="substitution-race">
      <Text fw={600} mb="xs">
        Substitution race
      </Text>
      <Stack gap="md">
        {race.map((p) => (
          <Stack key={p.product} gap="xs">
            <Text size="sm" fw={600}>
              {p.name}
            </Text>
            {p.rows.map((r) => (
              <Stack key={r.family} gap={0} data-testid={`race-${r.family}`}>
                <Group justify="space-between" wrap="nowrap">
                  <Text size="sm">{r.name}</Text>
                  <Badge
                    variant="light"
                    color={RACE_COLOUR[r.state]}
                    title={r.reason || undefined}
                    data-testid={`race-state-${r.family}`}
                    style={{ flexShrink: 0 }}
                  >
                    {RACE_LABEL[r.state]}
                  </Badge>
                </Group>
                <Group justify="space-between" wrap="nowrap">
                  <Text size="xs" c="dimmed">
                    Open to all {r.opens_label}
                    {firstLine(r)}
                  </Text>
                  {r.node && (
                    <Group gap="xs" wrap="nowrap">
                      <Anchor component={Link} size="xs" to={`/game/${slug}/research`}>
                        Research
                      </Anchor>
                      <ExplainButton
                        label={`the lead in ${r.name}`}
                        onClick={() => setExplain({ key: r.family, name: r.name })}
                        testId={`explain-race-${r.family}`}
                      />
                    </Group>
                  )}
                </Group>
              </Stack>
            ))}
          </Stack>
        ))}
      </Stack>
      {explain && (
        <PrecursorExplainDrawer
          slug={slug}
          node={explain.key}
          title={`Explain: ${explain.name}`}
          onClose={() => setExplain(null)}
        />
      )}
    </Card>
  );
}
