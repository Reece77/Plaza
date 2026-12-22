// PL-M3b: Explain for a site's output and quality and a product's margin (spec 17). The API
// builds every line from displayed values; this drawer only formats them: basis points as a
// percentage, cents as money, lots as whole numbers.
import { Drawer, Group, Stack, Text } from '@mantine/core';
import { formatMoney } from '../core/lib/format';
import {
  useMarginExplain,
  useSiteExplain,
  type SiteExplainKind,
  type SupplyExplain,
} from '../lib/api';

function shown(value: number, unit: string): string {
  if (unit === 'cents') return formatMoney(value);
  if (unit === 'bp') return `${(value / 100).toFixed(1)}%`;
  if (unit === 'lots') return `${value} lots`;
  return String(value);
}

const TOTAL: Readonly<Record<string, string>> = {
  output: 'Lots made',
  quality: 'Quality',
  margin: 'Margin a lot',
  cost: 'Cost a unit', // PL-M12
  risk: 'Scheduling risk',
  tracking: 'Tracking',
  lead: 'Output in this family',
};

export function SupplyExplainBody({ data }: { data: SupplyExplain }) {
  const sign = (i: number) =>
    i === 0 ? '' : data.how === 'multiply' ? '× ' : data.how === 'subtract' ? '− ' : '+ ';
  return (
    <Stack gap={4} data-testid={`supply-explain-${data.kind}`}>
      {data.lines.map((line, i) => (
        <Group key={line.label} justify="space-between" wrap="nowrap">
          <Text size="sm">{line.label}</Text>
          <Text size="sm" className="tst-num">
            {sign(i)}
            {shown(line.value, line.unit)}
          </Text>
        </Group>
      ))}
      <Group justify="space-between" style={{ borderTop: '1px solid var(--tst-rule)' }} pt={4}>
        <Text size="sm" fw={600}>
          {TOTAL[data.kind]}
        </Text>
        <Text size="sm" fw={600} className="tst-num" data-testid="supply-explain-total">
          {shown(data.total, data.unit)}
        </Text>
      </Group>
      {data.notes.length > 0 && (
        <Stack gap={2} mt="sm">
          {data.notes.map((n) => (
            <Group key={n.label} justify="space-between" wrap="nowrap">
              <Text size="xs" c="dimmed">
                {n.label}
              </Text>
              <Text size="xs" c="dimmed" className="tst-num">
                {shown(n.value, n.unit)}
              </Text>
            </Group>
          ))}
        </Stack>
      )}
    </Stack>
  );
}

export function SiteExplainDrawer({
  slug,
  siteId,
  what,
  onClose,
}: {
  slug: string;
  siteId: number;
  what: SiteExplainKind;
  onClose: () => void;
}) {
  const explain = useSiteExplain(slug, siteId, what, true);
  return (
    <Drawer opened onClose={onClose} position="right" title={`Site ${siteId}: ${what}`}>
      {explain.isPending && <Text size="sm">Loading…</Text>}
      {explain.data && <SupplyExplainBody data={explain.data} />}
      {explain.error && <Text c="red">{explain.error.message}</Text>}
    </Drawer>
  );
}

export function MarginExplainDrawer({
  slug,
  market,
  product,
  title,
  onClose,
}: {
  slug: string;
  market: string;
  product: string;
  title: string;
  onClose: () => void;
}) {
  const explain = useMarginExplain(slug, market, product, true);
  return (
    <Drawer opened onClose={onClose} position="right" title={`${title}: margin`}>
      {explain.isPending && <Text size="sm">Loading…</Text>}
      {explain.data && <SupplyExplainBody data={explain.data} />}
      {explain.error && <Text c="red">{explain.error.message}</Text>}
    </Drawer>
  );
}

export function ExplainButton({
  label,
  onClick,
  testId,
}: {
  label: string;
  onClick: () => void;
  testId: string;
}) {
  return (
    <button
      type="button"
      className="tst-explain"
      aria-label={`Explain ${label}`}
      title={`Explain ${label}`}
      data-testid={testId}
      onClick={(e) => {
        e.stopPropagation();
        onClick();
      }}
    >
      ?
    </button>
  );
}
