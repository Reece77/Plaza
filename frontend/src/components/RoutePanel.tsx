// PL-M3c: the selected route on the Territory map. Its path with who holds each plaza, its
// method's ratings, its terms on the map as it is (haul a lot, tolls, transit time, stored
// risk, capacity) with Explain on each, its crew, loads and cash, and the route actions. Every
// number comes from the API; this panel only formats it.
import {
  Badge,
  Button,
  Drawer,
  Group,
  NumberInput,
  Select,
  Stack,
  Switch,
  Text,
} from '@mantine/core';
import { useState } from 'react';
import { formatMoney } from '../core/lib/format';
import {
  useLogisticsAction,
  useRouteExplain,
  type LogisticsActionBody,
  type RouteData,
  type RouteExplain,
  type RouteExplainKind,
} from '../lib/api';
import { shownValue, STATUS } from '../lib/logistics';
import { ExplainButton } from './SupplyExplain';

const TOTAL: Readonly<Record<RouteExplainKind, string>> = {
  cost: 'Haul a lot (bulk 4)',
  transit: 'Transit time',
  risk: 'Stored risk',
  capacity: 'Lots a month',
};

export function RouteExplainBody({ data }: { data: RouteExplain }) {
  const sign = (i: number, value: number) =>
    i === 0 ? '' : data.how === 'multiply' ? '× ' : value < 0 ? '' : '+ ';
  return (
    <Stack gap={4} data-testid={`route-explain-${data.kind}`}>
      {data.lines.map((line, i) => (
        <Group key={line.label} justify="space-between" wrap="nowrap">
          <Text size="sm">{line.label}</Text>
          <Text size="sm" className="tst-num">
            {sign(i, line.value)}
            {shownValue(line.value, line.unit)}
          </Text>
        </Group>
      ))}
      <Group justify="space-between" style={{ borderTop: '1px solid var(--tst-rule)' }} pt={4}>
        <Text size="sm" fw={600}>
          {TOTAL[data.kind]}
        </Text>
        <Text size="sm" fw={600} className="tst-num" data-testid="route-explain-total">
          {shownValue(data.total, data.unit)}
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
                {shownValue(n.value, n.unit)}
              </Text>
            </Group>
          ))}
        </Stack>
      )}
    </Stack>
  );
}

function RouteExplainDrawer({
  slug,
  route,
  what,
  onClose,
}: {
  slug: string;
  route: RouteData;
  what: RouteExplainKind;
  onClose: () => void;
}) {
  const explain = useRouteExplain(slug, route.id, what, true);
  return (
    <Drawer opened onClose={onClose} position="right" title={`${route.name}: ${what}`}>
      {explain.isPending && <Text size="sm">Loading…</Text>}
      {explain.data && <RouteExplainBody data={explain.data} />}
      {explain.error && <Text c="red">{explain.error.message}</Text>}
    </Drawer>
  );
}

function Term({
  label,
  value,
  onExplain,
  testId,
}: {
  label: string;
  value: string;
  onExplain?: () => void;
  testId: string;
}) {
  return (
    <Group justify="space-between" wrap="nowrap">
      <Text size="sm">{label}</Text>
      <Text size="sm" className="tst-num" data-testid={testId}>
        {value}{' '}
        {onExplain && (
          <ExplainButton label={label} onClick={onExplain} testId={`${testId}-explain`} />
        )}
      </Text>
    </Group>
  );
}

function LoadForm({
  product,
  lots,
  onSet,
  busy,
}: {
  product: string;
  lots: number | null;
  onSet: (lots: number | null) => void;
  busy: boolean;
}) {
  const [value, setValue] = useState<number | ''>(lots ?? '');
  return (
    <Group align="flex-end" wrap="nowrap" gap="xs">
      <NumberInput
        size="xs"
        label={`${product} (lots a month; empty for all it can carry)`}
        min={0}
        value={value}
        onChange={(v) => setValue(typeof v === 'number' ? v : '')}
        data-testid={`route-load-${product}`}
      />
      <Button
        size="xs"
        disabled={busy}
        onClick={() => onSet(value === '' ? null : value)}
        data-testid={`route-load-${product}-save`}
      >
        Set
      </Button>
    </Group>
  );
}

export interface CrewOption {
  id: number;
  name: string;
}

export function RoutePanel({
  slug,
  route,
  crews,
  onAct,
}: {
  slug: string;
  route: RouteData;
  crews: CrewOption[];
  onAct?: (error: Error | null) => void;
}) {
  const action = useLogisticsAction(slug);
  const [explain, setExplain] = useState<RouteExplainKind | null>(null);
  const act = (body: LogisticsActionBody) =>
    action.mutate(body, { onSettled: (_d, error) => onAct?.(error ?? null) });
  const crewValue = route.crew_unit_id === null ? 'none' : String(route.crew_unit_id);
  return (
    <Stack gap="xs" data-testid="route-panel">
      <Group justify="space-between" wrap="nowrap">
        <Text fw={600} data-testid="route-name">
          {route.name}
        </Text>
        <Badge color={route.open ? 'green' : 'gray'} variant="light">
          {route.open ? 'Open' : 'Not run'}
        </Badge>
      </Group>
      <Text size="sm" c="dimmed">
        {route.method_name}
        {route.direct ? ' · direct' : ''} · {route.carries_cargo ? 'cargo' : 'cash only'}
        {route.carries_cash ? ', can carry cash' : ''}
      </Text>
      <Text size="xs" c="dimmed">
        Ratings (1-5): capacity {route.ratings.capacity}, cost {route.ratings.cost}, transit{' '}
        {route.ratings.transit_time}, heat {route.ratings.heat}, seizure risk{' '}
        {route.ratings.seizure_risk}
      </Text>
      <Group gap={4} data-testid="route-path">
        {route.path.map((stop, i) => (
          <Badge
            key={stop.key}
            size="sm"
            variant="outline"
            color={STATUS[stop.status]?.color ?? 'gray'}
            title={STATUS[stop.status]?.label}
          >
            {i > 0 ? '→ ' : ''}
            {stop.name}
          </Badge>
        ))}
      </Group>
      <Term
        label="Haul a lot (bulk 4)"
        value={formatMoney(route.haul_cents_per_lot)}
        onExplain={() => setExplain('cost')}
        testId="route-cost"
      />
      <Term
        label="Tolls, of cargo value"
        value={`${(route.toll_bp / 100).toFixed(1)}%`}
        testId="route-toll"
      />
      <Term
        label="Transit time"
        value={shownValue(route.transit_months, 'months')}
        onExplain={() => setExplain('transit')}
        testId="route-transit"
      />
      <Term
        label="Stored risk"
        value={`${(route.risk_bp / 100).toFixed(1)}%`}
        onExplain={() => setExplain('risk')}
        testId="route-risk"
      />
      <Term
        label="Lots a month"
        value={String(route.capacity_lots)}
        onExplain={() => setExplain('capacity')}
        testId="route-capacity"
      />
      {route.carries_cash && (
        <Term
          label="Cash a month"
          value={formatMoney(route.cash_capacity_cents)}
          testId="route-cash-capacity"
        />
      )}
      <Term
        label="Crew (weighted / needed)"
        value={`${(route.crew_weight_c / 100).toFixed(2)} / ${route.crew_needed}`}
        testId="route-crew"
      />
      {route.open && route.last_turn >= 0 && (
        <Text size="xs" c="dimmed" data-testid="route-last">
          Last month: {route.last_lots} lots left ({route.last_lost_lots} lost),{' '}
          {formatMoney(route.last_cash_cents)} cash sent; haul {formatMoney(route.last_haul_cents)},
          tolls {formatMoney(route.last_toll_cents)}, cash run{' '}
          {formatMoney(route.last_cash_cost_cents)}. {route.in_transit} consignments on the road.
        </Text>
      )}
      {action.error && (
        <Text size="sm" c="red" data-testid="route-error">
          {action.error.message}
        </Text>
      )}
      {route.open ? (
        <>
          <Select
            comboboxProps={{ keepMounted: false }}
            size="xs"
            label="Crew"
            data={[
              { value: 'none', label: 'No crew' },
              ...crews.map((c) => ({ value: String(c.id), label: c.name })),
            ]}
            value={crewValue}
            onChange={(v) =>
              v !== null &&
              act({
                kind: 'assign_route_crew',
                route_id: route.id,
                unit_id: v === 'none' ? null : Number(v),
              })
            }
            data-testid="route-crew-select"
            allowDeselect={false}
          />
          {route.carries_cash && (
            <Switch
              size="xs"
              label="Bring cash home"
              checked={route.cash}
              onChange={(e) =>
                act({ kind: 'set_route_cash', route_id: route.id, cash: e.currentTarget.checked })
              }
              data-testid="route-cash-switch"
            />
          )}
          {route.carries_cargo &&
            route.loads.map((l) => (
              <LoadForm
                key={`${l.product}-${l.lots}`}
                product={l.product}
                lots={l.lots}
                busy={action.isPending}
                onSet={(lots) =>
                  act({ kind: 'set_route_load', route_id: route.id, product: l.product, lots })
                }
              />
            ))}
          <Button
            size="xs"
            color="red"
            variant="light"
            disabled={action.isPending}
            onClick={() => act({ kind: 'close_route', route_id: route.id })}
            data-testid="route-close"
          >
            Close route
          </Button>
        </>
      ) : (
        <Button
          size="xs"
          disabled={action.isPending}
          onClick={() => act({ kind: 'open_route', route_id: route.id })}
          data-testid="route-open"
        >
          Open route
        </Button>
      )}
      {explain && (
        <RouteExplainDrawer
          slug={slug}
          route={route}
          what={explain}
          onClose={() => setExplain(null)}
        />
      )}
    </Stack>
  );
}
