// PL-M14: the world view on the Territory screen: one node a region, placed at the middle of its
// plazas, and the joins between them. Keyboard use is the map's: one tab stop, the arrow keys
// move, Home and End jump, Enter opens the region. Figures of a region not entered are the
// engine's estimates and say so.
import { Badge, Button, Card, Group, Stack, Text } from '@mantine/core';
import { useMemo, useState, type KeyboardEvent } from 'react';
import type { MapPlaza, Region, World } from '../lib/api';
import { labelSides, moveSelection, placePoints } from '../lib/mapNav';
import { regionLabel, shareLabel, STATUS_LABEL } from '../lib/regions';

const WIDTH = 640;
const HEIGHT = 420;
const MARGIN = 60;
const NODE_R = 16;
const LABEL_PX_PER_CHAR = 6.6;
const LABEL_GAP = NODE_R + 8; // from a region's centre to its name
const COLOUR: Readonly<Record<Region['status'], string>> = {
  entered: 'var(--tst-good)',
  trading: 'var(--tst-warn)',
  unentered: 'var(--tst-border)',
};

export function WorldMap({
  world,
  plazas,
  onOpen,
  onAnswer,
  busy,
}: {
  world: World;
  plazas: MapPlaza[];
  onOpen: (regionId: number) => void;
  onAnswer: (rivalId: number, accept: boolean) => void;
  busy: boolean;
}) {
  const [picked, setPicked] = useState(world.regions[0]?.id ?? 0);
  const placed = useMemo(
    () =>
      placePoints(
        world.regions.map((r) => {
          const own = plazas.filter((p) => p.region_id === r.id);
          const mean = (f: (p: MapPlaza) => number) =>
            own.reduce((sum, p) => sum + f(p), 0) / Math.max(1, own.length);
          return { id: r.id, lat: mean((p) => p.lat), lon: mean((p) => p.lon) };
        }),
        WIDTH,
        HEIGHT,
        MARGIN,
      ),
    [world, plazas],
  );
  const at = useMemo(() => new Map(placed.map((p) => [p.id, p])), [placed]);
  const sides = labelSides(
    placed.map((p, i) => ({
      ...p,
      labelWidth: LABEL_GAP + world.regions[i].name.length * LABEL_PX_PER_CHAR,
    })),
    WIDTH,
  );
  const current = world.regions.find((r) => r.id === picked) ?? world.regions[0];

  function onKeyDown(event: KeyboardEvent<SVGSVGElement>) {
    if (event.key === 'Enter') {
      event.preventDefault();
      event.stopPropagation(); // the game's own Enter plays a month (useGameHotkeys)
      onOpen(current.id);
      return;
    }
    const next = moveSelection(placed, current.id, event.key);
    if (next === null) return;
    event.preventDefault();
    setPicked(next);
  }

  return (
    <Group align="flex-start" wrap="wrap" gap="md">
      <Card withBorder p={0}>
        <svg
          width={WIDTH}
          height={HEIGHT}
          viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
          tabIndex={0}
          role="listbox"
          aria-label="World view: arrow keys move between regions, Enter opens one"
          aria-activedescendant={`region-${current.id}`}
          onKeyDown={onKeyDown}
          data-testid="world-map"
          style={{ display: 'block', background: 'var(--tst-bg)', outlineOffset: -2 }}
        >
          {world.joins.map((j) => {
            const [a, b] = [at.get(j.a_region), at.get(j.b_region)];
            if (!a || !b) return null;
            return (
              <line
                key={`${j.a}-${j.b}`}
                x1={a.x}
                y1={a.y}
                x2={b.x}
                y2={b.y}
                stroke="var(--tst-muted)"
                strokeWidth={2}
                strokeDasharray={j.by === 'sea' ? '6 4' : undefined}
                data-testid="world-join"
              />
            );
          })}
          {world.regions.map((r) => {
            const pos = at.get(r.id);
            if (!pos) return null;
            const isSelected = r.id === current.id;
            return (
              <g
                key={r.id}
                id={`region-${r.id}`}
                role="option"
                aria-selected={isSelected}
                aria-label={regionLabel(r)}
                data-testid="world-region"
                data-region-key={r.key}
                data-status={r.status}
                onClick={() => setPicked(r.id)}
                onDoubleClick={() => onOpen(r.id)}
                style={{ cursor: 'pointer' }}
              >
                {isSelected && (
                  <circle
                    cx={pos.x}
                    cy={pos.y}
                    r={NODE_R + 5}
                    fill="none"
                    stroke="var(--tst-text)"
                    strokeWidth={1.5}
                  />
                )}
                <circle
                  cx={pos.x}
                  cy={pos.y}
                  r={NODE_R}
                  fill={r.status === 'unentered' ? 'var(--tst-panel)' : COLOUR[r.status]}
                  stroke={r.wars > 0 ? 'var(--mantine-color-orange-6)' : COLOUR[r.status]}
                  strokeWidth={r.wars > 0 ? 4 : 2}
                />
                <text
                  x={sides.get(r.id) === 'end' ? pos.x - LABEL_GAP : pos.x + LABEL_GAP}
                  textAnchor={sides.get(r.id)}
                  y={pos.y + 4}
                  fontSize={12}
                  fontWeight={isSelected ? 700 : 400}
                  fill="var(--tst-text)"
                >
                  {r.name}
                </text>
              </g>
            );
          })}
        </svg>
      </Card>
      <Stack gap="md" w={320}>
        <Card withBorder data-testid="region-panel">
          <Group justify="space-between" mb={6}>
            <Text fw={600} data-testid="region-name">
              {current.name}
            </Text>
            <Badge variant="light" color="gray" data-testid="region-status">
              {STATUS_LABEL[current.status]}
            </Badge>
          </Group>
          {current.entered_label && (
            <Text size="xs" c="dimmed">
              Entered in {current.entered_label}
            </Text>
          )}
          <Text size="sm" data-testid="region-held">
            You hold {current.held} of {current.plazas} plazas
            {current.claims > 0 ? ` and claim ${current.claims}` : ''}
          </Text>
          <Text size="sm">Agency presence: {current.presence}</Text>
          {current.traffic && (
            <Text size="sm" data-testid="region-traffic">
              Traffic: {current.traffic} (estimate)
            </Text>
          )}
          {current.wars > 0 && <Text size="sm">Wars here: {current.wars}</Text>}
          <Text size="sm" fw={600} mt="xs">
            Holders{current.estimated ? ' (estimates)' : ''}
          </Text>
          {current.holders.map((h) => (
            <Group key={h.name} justify="space-between" wrap="nowrap" data-testid="region-holder">
              <Text size="sm">{h.name}</Text>
              <Text size="sm" className="tst-num">
                {shareLabel(h.share_low_bp, h.share_high_bp)}
              </Text>
            </Group>
          ))}
          {current.holders.length === 0 && (
            <Text size="sm" c="dimmed">
              No organisation holds a plaza here.
            </Text>
          )}
          <Button size="xs" mt="sm" onClick={() => onOpen(current.id)} data-testid="region-open">
            Open its map
          </Button>
          {current.status !== 'entered' && (
            <Text size="xs" c="dimmed" mt="xs">
              Send a crew to one of its plazas, next to one you hold, to enter it. That cannot be
              undone.
            </Text>
          )}
        </Card>
        {world.offers.map((o) => (
          <Card withBorder key={o.rival_id} data-testid="alliance-offer">
            <Text size="sm" mb="xs">
              {o.rival} offers an alliance, open until the end of {o.until_label}.
            </Text>
            <Group gap={6}>
              <Button size="compact-xs" disabled={busy} onClick={() => onAnswer(o.rival_id, true)}>
                Accept
              </Button>
              <Button
                size="compact-xs"
                variant="default"
                disabled={busy}
                onClick={() => onAnswer(o.rival_id, false)}
              >
                Decline
              </Button>
            </Group>
          </Card>
        ))}
        <Text size="xs" c="dimmed">
          ● present · ○ not entered · ━ joined by road · ╍ joined by sea. Focus the map, then use
          the arrow keys; Enter opens a region.
        </Text>
      </Stack>
    </Group>
  );
}
