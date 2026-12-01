import { Group, Progress, Text } from '@mantine/core';
import { strainBand } from '../core/lib/attr';

const COLORS = { ok: 'var(--tst-accent)', high: 'var(--tst-warn)', burnout: 'red' } as const;

/** A member's strain, 0-100, as the API gives it, colored by sim-core's strain band. */
export function StrainMeter({ strain, burntOut }: { strain: number; burntOut: boolean }) {
  const band = strainBand(strain);
  return (
    <Group gap={6} wrap="nowrap" title={`Strain ${strain}`} data-testid="strain">
      <Progress value={strain} color={COLORS[band]} w={60} size="sm" aria-label="Strain" />
      <Text size="xs" className="tst-num">
        {strain}
        {burntOut ? ' (burnt out)' : ''}
      </Text>
    </Group>
  );
}
