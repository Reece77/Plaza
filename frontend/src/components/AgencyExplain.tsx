// PL-M5b: Explain for the agency's warnings and for cases (spec 17; ADR PL-0006). Each term is
// shown by band (none, low, moderate, high); no utility, odds or intel value is sent or shown.
import { Badge, Drawer, Group, Stack, Text } from '@mantine/core';
import { useAgencyExplain, useCaseExplain, type TargetKind, type TermBand } from '../lib/api';
import { termColour } from '../lib/agency';

export function TermBands({ terms }: { terms: TermBand[] }) {
  return (
    <Stack gap={6} data-testid="agency-explain">
      {terms.map((t) => (
        <Group key={t.key} justify="space-between" wrap="nowrap" data-testid="agency-explain-term">
          <Text size="sm">{t.label}</Text>
          <Badge variant="light" color={termColour(t.band)}>
            {t.band}
          </Badge>
        </Group>
      ))}
    </Stack>
  );
}

export function WarningExplainDrawer({
  slug,
  target,
  title,
  onClose,
}: {
  slug: string;
  target: { kind: TargetKind; id: number };
  title: string;
  onClose: () => void;
}) {
  const explain = useAgencyExplain(slug, target);
  return (
    <Drawer opened onClose={onClose} position="right" title={title} size="md">
      {explain.isPending && <Text size="sm">Loading…</Text>}
      {explain.data && (
        <Stack gap="sm">
          <Text size="sm">
            Attention: <b>{explain.data.attention}</b>
          </Text>
          <Text size="xs" c="dimmed">
            What draws the agency&apos;s attention, each by band.
          </Text>
          <TermBands terms={explain.data.terms} />
        </Stack>
      )}
      {explain.error && <Text c="red">{explain.error.message}</Text>}
    </Drawer>
  );
}

export function CaseExplainDrawer({
  slug,
  caseId,
  title,
  onClose,
}: {
  slug: string;
  caseId: number;
  title: string;
  onClose: () => void;
}) {
  const explain = useCaseExplain(slug, caseId);
  return (
    <Drawer opened onClose={onClose} position="right" title={title} size="md">
      {explain.isPending && <Text size="sm">Loading…</Text>}
      {explain.data && (
        <Stack gap="sm">
          <Text size="sm" data-testid="case-explain-range">
            Odds: {explain.data.case.odds_low_pct}–{explain.data.case.odds_high_pct}%
          </Text>
          <Text size="xs" c="dimmed">
            What moves the case&apos;s odds, each by band.
          </Text>
          <TermBands terms={explain.data.terms} />
        </Stack>
      )}
      {explain.error && <Text c="red">{explain.error.message}</Text>}
    </Drawer>
  );
}
