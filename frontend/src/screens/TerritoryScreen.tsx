// The Territory map (spec 9, 17; PL-M0b's spike, live from PL-M3a): plazas and edges from
// plazas.yaml, each plaza coloured by its holder (yours, a claim, or unaligned) with its control
// as a ring and a contested plaza marked. One tab stop; the arrow keys move to the nearest
// plaza in that direction, Home and End to the first and last. The panel shows the selected
// plaza's values with Explain for control and yield, and the player's territory actions.
// PL-M3c draws the routes over the edges: open routes solid, the rest of the catalogue dashed
// when shown, the selected route bold; the route panel shows its terms with Explain and the
// route actions.
// Every number comes from the API; this screen only formats it (basis points shown 0-100).
import {
  Anchor,
  Alert,
  Badge,
  Button,
  Card,
  Drawer,
  Group,
  NumberInput,
  SegmentedControl,
  Select,
  Stack,
  Text,
  Title,
} from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState, type KeyboardEvent } from 'react';
import { Link, useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { HeatBand, HeatExplainDrawer } from '../components/HeatExplain';
import { RoutePanel } from '../components/RoutePanel';
import { PlazaHolder } from '../components/PlazaHolder';
import { WorldMap } from '../components/WorldMap';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoney } from '../core/lib/format';
import {
  useAlliances,
  useConflictAction,
  useMap,
  useWars,
  useWorld,
  useOrganisation,
  usePlazaExplain,
  useRoutes,
  useTerritoryAction,
  type MapPlaza,
  type PlazaExplain,
  type PlazaExplainKind,
  type TerritoryActionBody,
} from '../lib/api';
import { bandFill } from '../lib/heat';
import { countryName } from '../lib/regions';
import { labelSides, moveSelection, placePoints } from '../lib/mapNav';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';

const WIDTH = 640;
const HEIGHT = 660;
const MARGIN = 30;
const LABEL_PX_PER_CHAR = 5.6; // the 10px label font's average glyph width
const RING_R = 11;
const RING = 2 * Math.PI * RING_R;
const KIND_LABEL: Readonly<Record<string, string>> = {
  district: 'District',
  crossing: 'Border crossing',
  port: 'Port',
  corridor: 'Corridor segment',
};
const ZONE_COLOUR: Readonly<Record<string, string>> = {
  producing_region: 'var(--tst-good)',
  transit_corridor: 'var(--tst-warn)',
  consumer_market: 'var(--tst-accent)',
};
const CONTESTED = 'var(--mantine-color-red-6)';
const AT_WAR = 'var(--mantine-color-orange-6)'; // PL-M7b: a plaza an active war is fought over
const WORLD = 'world';
const helper = createColumnHelper<GameTableFeatures, MapPlaza>();

/** Basis points shown as a whole number 0-100. */
const points = (bp: number | null | undefined) => (bp == null ? '—' : String(Math.round(bp / 100)));

// PL-M7a: each rival organisation's colour on the map, by its id (a display choice only).
const RIVAL_COLOURS = ['grape', 'orange', 'cyan', 'pink', 'lime', 'indigo', 'yellow', 'violet'];
const rivalColour = (id: number) =>
  `var(--mantine-color-${RIVAL_COLOURS[id % RIVAL_COLOURS.length]}-6)`;

function holderLabel(p: MapPlaza): string {
  if (p.org_kind === 'rival' && p.org_name) return p.org_name; // PL-M7a
  if (!p.entered) return 'Held by the region’s organisations'; // PL-M14: not simulated
  if (p.holder === 'unaligned') {
    if (p.splinter_name) return `Splinter (${p.splinter_name})`;
    return p.rival_claim_name ? `Unaligned (claimed by ${p.rival_claim_name})` : 'Unaligned';
  }
  if (p.claim) return 'Your claim';
  return p.contested ? 'Yours, contested' : 'Yours';
}

function holderColour(p: MapPlaza): string {
  if (p.org_kind === 'rival' && p.org_id != null) return rivalColour(p.org_id); // PL-M7a
  if (p.holder === 'unaligned') return 'var(--tst-border)';
  return p.claim ? 'var(--tst-warn)' : 'var(--tst-good)';
}

function Marker({ kind, x, y, colour }: { kind: string; x: number; y: number; colour: string }) {
  if (kind === 'crossing') {
    const r = 8;
    return (
      <polygon points={`${x},${y - r} ${x + r},${y} ${x},${y + r} ${x - r},${y}`} fill={colour} />
    );
  }
  if (kind === 'port') return <rect x={x - 6} y={y - 6} width={12} height={12} fill={colour} />;
  if (kind === 'corridor')
    return <circle cx={x} cy={y} r={5} fill="var(--tst-panel)" stroke={colour} strokeWidth={2} />;
  return <circle cx={x} cy={y} r={6} fill={colour} />;
}

function heldIn(p: MapPlaza): string {
  const lo = p.months_to_held_lo;
  const hi = p.months_to_held_hi;
  if (lo == null) return 'Not held at this target: more members or upkeep needed';
  if (hi == null) return `Held in ${lo} months or more at this target`;
  return lo === hi
    ? `Held in ${lo} months at this target`
    : `Held in ${lo}–${hi} months at this target`;
}

// --- Explain ------------------------------------------------------------------------------

function lineValue(value: number, unit: string, signed: boolean): string {
  if (unit === 'cents') return formatMoney(value);
  if (unit === 'bp') {
    const shown = (value / 100).toFixed(1);
    return signed && value > 0 ? `+${shown}` : shown;
  }
  return String(value);
}

function ExplainBody({ data }: { data: PlazaExplain }) {
  const control = data.kind === 'control';
  return (
    <Stack gap={4} data-testid={`plaza-explain-${data.kind}`}>
      {data.lines.map((line) => (
        <Group key={line.label} justify="space-between" wrap="nowrap">
          <Text size="sm">{line.label}</Text>
          <Text size="sm" className="tst-num">
            {control || line.unit === 'cents'
              ? lineValue(line.value, line.unit, control)
              : `× ${(line.value / 100).toFixed(0)}%`}
          </Text>
        </Group>
      ))}
      <Group justify="space-between" style={{ borderTop: '1px solid var(--tst-rule)' }} pt={4}>
        <Text size="sm" fw={600}>
          {control ? 'Target' : 'Tax this month'}
        </Text>
        <Text size="sm" fw={600} className="tst-num" data-testid="plaza-explain-total">
          {lineValue(data.total, data.unit, false)}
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
                {lineValue(
                  n.value,
                  n.unit,
                  n.label.includes('change') || n.label.includes('drift'),
                )}
              </Text>
            </Group>
          ))}
        </Stack>
      )}
    </Stack>
  );
}

function ExplainDrawer({
  slug,
  plaza,
  what,
  onClose,
}: {
  slug: string;
  plaza: MapPlaza;
  what: PlazaExplainKind;
  onClose: () => void;
}) {
  const explain = usePlazaExplain(slug, plaza.id, what, true);
  return (
    <Drawer
      opened
      onClose={onClose}
      position="right"
      title={`${plaza.name}: ${what === 'control' ? 'control' : 'tax yield'}`}
    >
      {explain.isPending && <Text size="sm">Loading…</Text>}
      {explain.data && <ExplainBody data={explain.data} />}
      {explain.error && <Text c="red">{explain.error.message}</Text>}
    </Drawer>
  );
}

function ExplainButton({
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
      onClick={onClick}
    >
      ?
    </button>
  );
}

// --- the plaza panel -----------------------------------------------------------------------

type Act = (body: TerritoryActionBody) => void;

function SpendingForm({ plaza, act, max }: { plaza: MapPlaza; act: Act; max: [number, number] }) {
  const [upkeep, setUpkeep] = useState<number>(plaza.upkeep_cents / 100);
  const [patronage, setPatronage] = useState<number>(plaza.patronage_cents / 100);
  return (
    <Stack gap={4}>
      <Group grow>
        <NumberInput
          size="xs"
          label="Upkeep $/month"
          min={0}
          max={max[0] / 100}
          value={upkeep}
          onChange={(v) => setUpkeep(Number(v) || 0)}
          data-testid="plaza-upkeep"
        />
        <NumberInput
          size="xs"
          label="Patronage $/month"
          min={0}
          max={max[1] / 100}
          value={patronage}
          onChange={(v) => setPatronage(Number(v) || 0)}
          data-testid="plaza-patronage"
        />
      </Group>
      <Button
        size="compact-xs"
        variant="default"
        data-testid="plaza-spending-save"
        onClick={() =>
          act({
            kind: 'set_plaza_spending',
            plaza_id: plaza.id,
            upkeep_cents: Math.round(upkeep * 100),
            patronage_cents: Math.round(patronage * 100),
          })
        }
      >
        Set spending
      </Button>
    </Stack>
  );
}

function PlazaPanel({
  slug,
  plaza,
  byId,
  zoneName,
  homeId,
  taxLevels,
  maxSpend,
  units,
  act,
  busy,
  onSelect,
}: {
  slug: string;
  plaza: MapPlaza;
  byId: Map<number, MapPlaza>;
  zoneName: Map<string, string>;
  homeId: number;
  taxLevels: string[];
  maxSpend: [number, number];
  units: { id: number; name: string; kind: string; plaza_id: number | null }[];
  act: Act;
  busy: boolean;
  onSelect: (id: number) => void;
}) {
  const [explain, setExplain] = useState<PlazaExplainKind | null>(null);
  const [heatOpen, setHeatOpen] = useState(false); // PL-M5a
  const [unitPick, setUnitPick] = useState<string | null>(null);
  const ours = plaza.holder === 'player';
  const assignable = units.filter((u) => u.kind === 'crew' || u.kind === 'cell');
  const working = assignable.filter((u) => plaza.unit_ids.includes(u.id));
  const canAssign = ours || plaza.can_claim || plaza.can_attack;
  return (
    <Stack gap={6}>
      <Text fw={600} size="lg" data-testid="plaza-name">
        {plaza.name}
      </Text>
      <Group gap={6}>
        <Badge variant="light" color="gray">
          {KIND_LABEL[plaza.kind] ?? plaza.kind}
        </Badge>
        <Badge variant="light" style={{ color: ZONE_COLOUR[plaza.zone] }}>
          {zoneName.get(plaza.zone) ?? plaza.zone}
        </Badge>
        {plaza.id === homeId && (
          <Badge variant="light" color="teal" data-testid="plaza-home">
            Home
          </Badge>
        )}
      </Group>
      <Text size="sm" c="dimmed">
        {plaza.state}, {countryName(plaza.country)}
      </Text>
      {plaza.site_ids.length > 0 && (
        <Text size="sm" data-testid="plaza-sites">
          Sites:{' '}
          <Link to={`/game/${slug}/sites`}>
            {plaza.site_ids.map((id) => `Site ${id}`).join(', ')}
          </Link>
        </Text>
      )}
      {plaza.fronts.length > 0 && (
        <Text size="sm" data-testid="plaza-fronts">
          Fronts: <Link to={`/game/${slug}/books`}>{plaza.fronts.join(', ')}</Link>
        </Text>
      )}
      <Text
        size="sm"
        data-testid="plaza-holder"
        style={{ color: plaza.contested ? CONTESTED : undefined }}
      >
        {holderLabel(plaza)}
      </Text>
      {ours && <PlazaHolder slug={slug} plaza={plaza} />}
      {plaza.heat_band && (
        <Group justify="space-between" data-testid="plaza-heat">
          <Text size="sm">
            Heat{' '}
            <ExplainButton
              label="heat"
              testId="explain-plaza-heat"
              onClick={() => setHeatOpen(true)}
            />
          </Text>
          <HeatBand band={plaza.heat_band} testId="plaza-heat-band" />
        </Group>
      )}
      {heatOpen && (
        <HeatExplainDrawer
          slug={slug}
          target={{ kind: 'plaza', plazaId: plaza.id }}
          title={`Heat: ${plaza.name}`}
          onClose={() => setHeatOpen(false)}
        />
      )}
      {ours && (
        <Stack gap={2}>
          <Group justify="space-between">
            <Text size="sm">
              Control{' '}
              <ExplainButton
                label="control"
                testId="explain-control"
                onClick={() => setExplain('control')}
              />
            </Text>
            <Text size="sm" className="tst-num" data-testid="plaza-control">
              {points(plaza.control_bp)} → {points(plaza.control_target_bp)}
            </Text>
          </Group>
          <Group justify="space-between">
            <Text size="sm">Local loyalty</Text>
            <Text size="sm" className="tst-num" data-testid="plaza-loyalty">
              {points(plaza.loyalty_bp)}
            </Text>
          </Group>
          <Group justify="space-between">
            <Text size="sm">
              Tax a month{' '}
              <ExplainButton
                label="tax yield"
                testId="explain-yield"
                onClick={() => setExplain('yield')}
              />
            </Text>
            <Text size="sm" className="tst-num" data-testid="plaza-yield">
              {formatMoney(plaza.yield_cents)}
            </Text>
          </Group>
          {plaza.claim && (
            <Text size="xs" c="dimmed" data-testid="plaza-months-to-held">
              {heldIn(plaza)}
            </Text>
          )}
          <Text size="xs" c="dimmed">
            {plaza.members} member(s) work here
            {working.length > 0 ? `: ${working.map((u) => u.name).join(', ')}` : ''}
          </Text>
        </Stack>
      )}
      {ours && !plaza.claim && (
        <SegmentedControl
          size="xs"
          data={taxLevels.map((l) => ({ value: l, label: l[0].toUpperCase() + l.slice(1) }))}
          value={plaza.tax_level ?? 'standard'}
          onChange={(level) => act({ kind: 'set_tax_level', plaza_id: plaza.id, level })}
          disabled={busy}
          data-testid="plaza-tax-level"
        />
      )}
      {ours && <SpendingForm key={plaza.id} plaza={plaza} act={act} max={maxSpend} />}
      {canAssign && assignable.length > 0 && (
        <Group gap={6} align="flex-end" wrap="nowrap">
          <Select
            size="xs"
            label={
              ours
                ? 'Assign a crew or cell'
                : !plaza.entered
                  ? 'Send a crew or cell (enters the region, and may open a war)'
                  : plaza.can_attack
                    ? 'Send a crew or cell (opens a war)'
                    : 'Claim with a crew or cell'
            }
            placeholder="Crew or cell"
            data={assignable.map((u) => ({ value: String(u.id), label: u.name }))}
            value={unitPick}
            onChange={setUnitPick}
            data-testid="plaza-unit-pick"
            style={{ flex: 1 }}
          />
          <Button
            size="xs"
            disabled={!unitPick || busy}
            data-testid="plaza-assign"
            onClick={() =>
              act({ kind: 'assign_unit', unit_id: Number(unitPick), plaza_id: plaza.id })
            }
          >
            {ours
              ? 'Assign'
              : !plaza.entered
                ? 'Enter the region'
                : plaza.can_attack
                  ? 'Open a war'
                  : 'Start claim'}
          </Button>
        </Group>
      )}
      {!ours && !plaza.can_claim && !plaza.can_attack && (
        <Text size="xs" c="dimmed" data-testid="claim-refusal">
          {plaza.splinter_name
            ? `Held by ${plaza.splinter_name}'s splinter crew; no claim until it is dealt with.`
            : 'A claim needs a plaza you hold next to it.'}
        </Text>
      )}
      {ours && (
        <Group gap={6}>
          {working.map((u) => (
            <Button
              key={u.id}
              size="compact-xs"
              variant="default"
              onClick={() => act({ kind: 'assign_unit', unit_id: u.id, plaza_id: null })}
            >
              Withdraw {u.name}
            </Button>
          ))}
          {!plaza.claim && plaza.id !== homeId && (
            <Button
              size="compact-xs"
              variant="default"
              onClick={() => act({ kind: 'set_home_plaza', plaza_id: plaza.id })}
            >
              Make home
            </Button>
          )}
          {plaza.id !== homeId && (
            <Button
              size="compact-xs"
              variant="default"
              color="red"
              onClick={() => act({ kind: 'release_plaza', plaza_id: plaza.id })}
              data-testid="plaza-release"
            >
              Release
            </Button>
          )}
        </Group>
      )}
      <Text size="sm" mt="xs">
        Neighbours
      </Text>
      <Group gap={6}>
        {plaza.neighbours.map((n) => (
          <Button
            key={n}
            size="compact-xs"
            variant="default"
            onClick={() => onSelect(n)}
            data-testid="plaza-neighbour"
          >
            {byId.get(n)?.name ?? n}
          </Button>
        ))}
      </Group>
      {explain && (
        <ExplainDrawer slug={slug} plaza={plaza} what={explain} onClose={() => setExplain(null)} />
      )}
    </Stack>
  );
}

// --- the screen ----------------------------------------------------------------------------

export function TerritoryScreen() {
  const { slug = '' } = useParams();
  const map = useMap(slug);
  const org = useOrganisation(slug);
  const action = useTerritoryAction(slug);
  const routes = useRoutes(slug);
  const wars = useWars(slug); // PL-M7b
  const alliances = useAlliances(slug);
  const [selected, setSelected] = useState<number | null>(null);
  const [routeId, setRouteId] = useState<number | null>(null);
  const [allRoutes, setAllRoutes] = useState<'open' | 'all'>('open');
  const [shade, setShade] = useState<'holders' | 'heat'>('holders'); // PL-M5a: the heat view
  const [routeHeatOpen, setRouteHeatOpen] = useState(false);
  const world = useWorld(slug); // PL-M14
  const conflict = useConflictAction(slug);
  const [region, setRegion] = useState<string>('1'); // PL-M14: a region's id, or the world view
  const everyPlaza = useMemo(() => map.data?.plazas ?? [], [map.data]);
  const plazas = useMemo(
    () => everyPlaza.filter((p) => String(p.region_id) === region),
    [everyPlaza, region],
  );
  const placed = useMemo(() => placePoints(plazas, WIDTH, HEIGHT, MARGIN), [plazas]);
  const at = useMemo(() => new Map(placed.map((p) => [p.id, p])), [placed]);
  const sides = useMemo(
    () =>
      labelSides(
        placed.map((p, i) => ({ ...p, labelWidth: plazas[i].name.length * LABEL_PX_PER_CHAR })),
        WIDTH,
      ),
    [placed, plazas],
  );
  const byId = useMemo(() => new Map(everyPlaza.map((p) => [p.id, p])), [everyPlaza]);
  const warAt = useMemo(() => {
    const out = new Map<number, { id: number; sides: string }>(); // PL-M7b: plaza -> its war
    for (const w of wars.data?.wars ?? [])
      if (w.status === 'active')
        for (const f of w.fronts)
          out.set(f.plaza_id, { id: w.id, sides: `${w.attacker.name} against ${w.defender.name}` });
    return out;
  }, [wars.data]);
  const rivalsOnMap = useMemo(() => {
    const seen = new Map<number, string>(); // PL-M7a: the legend's organisations, by id
    for (const p of plazas)
      if (p.org_kind === 'rival' && p.org_id != null && p.org_name) seen.set(p.org_id, p.org_name);
    return [...seen.entries()].sort((a, b) => a[0] - b[0]);
  }, [plazas]);
  const zoneName = useMemo(
    () => new Map((map.data?.zones ?? []).map((z) => [z.id, z.name])),
    [map.data],
  );
  const unitName = useMemo(
    () => new Map((org.data?.units ?? []).map((u) => [u.id, u.name])),
    [org.data],
  );
  const columns = useMemo(
    () =>
      helper.columns([
        helper.accessor('name', { header: 'Plaza' }),
        helper.accessor('kind', { header: 'Kind', cell: ({ getValue }) => KIND_LABEL[getValue()] }),
        helper.accessor('zone', {
          header: 'Zone',
          cell: ({ getValue }) => zoneName.get(getValue()) ?? getValue(),
        }),
        helper.accessor((p) => holderLabel(p), { id: 'holder', header: 'Holder' }),
        helper.accessor('control_bp', {
          header: 'Control',
          cell: ({ getValue }) => <span className="tst-num">{points(getValue())}</span>,
        }),
        helper.accessor('loyalty_bp', {
          header: 'Loyalty',
          cell: ({ getValue }) => <span className="tst-num">{points(getValue())}</span>,
        }),
        helper.accessor('yield_cents', {
          header: 'Tax a month',
          cell: ({ getValue }) => <span className="tst-num">{formatMoney(getValue())}</span>,
        }),
        helper.accessor('contested', {
          header: 'Contested',
          cell: ({ getValue }) => (getValue() ? 'Yes' : ''),
        }),
        helper.accessor((p) => p.unit_ids.map((u) => unitName.get(u) ?? u).join(', '), {
          id: 'units',
          header: 'Units',
        }),
      ]),
    [zoneName, unitName],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data: plazas,
    getRowId: (row) => String(row.id),
  });

  if (map.isPending) return <Loading />;
  if (!map.data) return <LoadError title="Territory map" error={map.error} />;
  const m = map.data;
  const current = plazas.find((p) => p.id === selected) ?? plazas[0];
  const select = (id: number) => {
    const to = byId.get(id); // PL-M14: a neighbour across a join lies on another region's map
    if (to) setRegion(String(to.region_id));
    setSelected(id);
  };
  const act: Act = (body) => action.mutate(body);
  const shownRoutes = m.routes.filter((r) => allRoutes === 'all' || r.open || r.id === routeId);
  const currentRoute = (routes.data ?? []).find(
    (r) => r.id === (routeId ?? m.routes.find((x) => x.open)?.id),
  );
  const routeHeat = m.routes.find((r) => r.id === currentRoute?.id)?.heat_band ?? null; // PL-M5a
  const crews = (org.data?.units ?? [])
    .filter((u) => u.kind !== 'region')
    .map((u) => ({ id: u.id, name: u.name }));

  function onKeyDown(event: KeyboardEvent<SVGSVGElement>) {
    if (!current) return;
    const next = moveSelection(placed, current.id, event.key);
    if (next === null) return;
    event.preventDefault();
    setSelected(next);
  }

  return (
    <>
      <Title order={2} mb="md">
        Territory map
      </Title>
      {world.data && (
        <SegmentedControl
          size="xs"
          mb="xs"
          mr="md"
          data={[
            ...world.data.regions.map((r) => ({ value: String(r.id), label: r.name })),
            { value: WORLD, label: 'World' },
          ]}
          value={region}
          onChange={setRegion}
          aria-label="Region"
          data-testid="region-select"
        />
      )}
      {conflict.error && (
        <Alert color="red" mb="sm" withCloseButton onClose={() => conflict.reset()}>
          {conflict.error.message}
        </Alert>
      )}
      {action.error && (
        <Alert
          color="red"
          mb="sm"
          data-testid="territory-error"
          withCloseButton
          onClose={() => action.reset()}
        >
          {action.error.message}
        </Alert>
      )}
      {region === WORLD && world.data && (
        <WorldMap
          world={world.data}
          plazas={everyPlaza}
          onOpen={(id) => setRegion(String(id))}
          onAnswer={(rival_id, accept) =>
            conflict.mutate({ kind: 'answer_alliance', rival_id, accept })
          }
          busy={conflict.isPending}
        />
      )}
      {region !== WORLD && (
        <>
          <SegmentedControl
            size="xs"
            mb="xs"
            data={[
              { value: 'holders', label: 'Holders' },
              { value: 'heat', label: 'Heat' },
            ]}
            value={shade}
            onChange={(v) => setShade(v as 'holders' | 'heat')}
            aria-label="Map view"
            data-testid="map-view-toggle"
          />
          <Group align="flex-start" wrap="wrap" gap="md">
            <Card withBorder p={0}>
              <svg
                width={WIDTH}
                height={HEIGHT}
                viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
                tabIndex={0}
                role="listbox"
                aria-label="Territory map: arrow keys move between plazas"
                aria-activedescendant={current ? `plaza-${current.id}` : undefined}
                onKeyDown={onKeyDown}
                data-testid="territory-map"
                style={{ display: 'block', background: 'var(--tst-bg)', outlineOffset: -2 }}
              >
                {m.edges.map((e) => {
                  const a = at.get(e.a);
                  const b = at.get(e.b);
                  if (!a || !b) return null;
                  const lit = current !== undefined && (e.a === current.id || e.b === current.id);
                  return (
                    <line
                      key={`${e.a}-${e.b}`}
                      x1={a.x}
                      y1={a.y}
                      x2={b.x}
                      y2={b.y}
                      stroke={lit ? 'var(--tst-text-2)' : 'var(--tst-border)'}
                      strokeWidth={lit ? 2 : 1.5}
                      data-testid="map-edge"
                    />
                  );
                })}
                {shownRoutes.map((r) => {
                  const pts = r.path.map((id) => at.get(id)).filter((x) => x !== undefined);
                  const bold = currentRoute?.id === r.id;
                  return (
                    <polyline
                      key={`route-${r.id}`}
                      points={pts.map((q) => `${q.x},${q.y}`).join(' ')}
                      fill="none"
                      stroke={r.open ? 'var(--tst-accent)' : 'var(--tst-muted)'}
                      strokeOpacity={bold ? 1 : 0.6}
                      strokeWidth={bold ? 4 : 2.5}
                      strokeDasharray={r.direct || !r.open ? '6 4' : undefined}
                      strokeLinejoin="round"
                      onClick={() => setRouteId(r.id)}
                      style={{ cursor: 'pointer' }}
                      data-testid="map-route"
                      data-route-id={r.id}
                      data-open={r.open}
                    >
                      <title>{r.name}</title>
                    </polyline>
                  );
                })}
                {plazas.map((p) => {
                  const pos = at.get(p.id);
                  if (!pos) return null;
                  const isSelected = current?.id === p.id;
                  const share = (p.control_bp ?? 0) / 10000;
                  return (
                    <g
                      key={p.id}
                      id={`plaza-${p.id}`}
                      role="option"
                      aria-selected={isSelected}
                      aria-label={`${p.name}, ${KIND_LABEL[p.kind] ?? p.kind}, ${holderLabel(p)}`}
                      data-testid="map-plaza"
                      data-plaza-key={p.key}
                      data-holder={p.org_kind === 'rival' ? 'rival' : p.claim ? 'claim' : p.holder}
                      data-contested={p.contested}
                      data-heat-band={p.heat_band ?? 'none'}
                      onClick={() => setSelected(p.id)}
                      style={{ cursor: 'pointer' }}
                    >
                      {p.holder === 'player' && (
                        <circle
                          cx={pos.x}
                          cy={pos.y}
                          r={RING_R}
                          fill="none"
                          stroke={holderColour(p)}
                          strokeWidth={3}
                          strokeDasharray={`${share * RING} ${RING}`}
                          transform={`rotate(-90 ${pos.x} ${pos.y})`}
                          data-testid="control-ring"
                        />
                      )}
                      {p.contested && (
                        <circle
                          cx={pos.x}
                          cy={pos.y}
                          r={RING_R + 4}
                          fill="none"
                          stroke={CONTESTED}
                          strokeWidth={1.5}
                          strokeDasharray="3 2"
                          data-testid="contested-mark"
                        />
                      )}
                      {warAt.has(p.id) && (
                        <circle
                          cx={pos.x}
                          cy={pos.y}
                          r={RING_R + 6}
                          fill="none"
                          stroke={AT_WAR}
                          strokeWidth={2.5}
                          data-testid="war-mark"
                        >
                          <title>{warAt.get(p.id)?.sides}</title>
                        </circle>
                      )}
                      {isSelected && (
                        <circle
                          cx={pos.x}
                          cy={pos.y}
                          r={RING_R + 8}
                          fill="none"
                          stroke="var(--tst-text)"
                          strokeWidth={1.5}
                        />
                      )}
                      <Marker
                        kind={p.kind}
                        x={pos.x}
                        y={pos.y}
                        colour={shade === 'heat' ? bandFill(p.heat_band) : holderColour(p)}
                      />
                      <text
                        x={sides.get(p.id) === 'end' ? pos.x - 14 : pos.x + 14}
                        textAnchor={sides.get(p.id)}
                        y={pos.y + 4}
                        fontSize={10}
                        fontWeight={isSelected ? 700 : 400}
                        fill={isSelected ? 'var(--tst-text)' : 'var(--tst-muted)'}
                      >
                        {p.name}
                      </text>
                    </g>
                  );
                })}
              </svg>
            </Card>
            <Stack gap="md" w={320}>
              <Card withBorder data-testid="plaza-panel">
                {current && (
                  <PlazaPanel
                    slug={slug}
                    plaza={current}
                    byId={byId}
                    zoneName={zoneName}
                    homeId={m.home_plaza_id}
                    taxLevels={m.tax_levels}
                    maxSpend={[m.max_upkeep_cents, m.max_patronage_cents]}
                    units={(org.data?.units ?? []).map((u) => ({
                      id: u.id,
                      name: u.name,
                      kind: u.kind,
                      plaza_id: u.plaza_id,
                    }))}
                    act={act}
                    busy={action.isPending}
                    onSelect={select}
                  />
                )}
                {current && warAt.has(current.id) && (
                  <Anchor
                    component={Link}
                    to={`/game/${slug}/wars/${warAt.get(current.id)?.id}`}
                    size="sm"
                    mt="xs"
                    display="block"
                    data-testid="plaza-war-link"
                  >
                    At war: {warAt.get(current.id)?.sides}
                  </Anchor>
                )}
              </Card>
              <Card withBorder>
                <Group justify="space-between" mb="xs">
                  <Text size="sm" fw={600}>
                    Routes
                  </Text>
                  <SegmentedControl
                    size="xs"
                    data={[
                      { value: 'open', label: 'Open' },
                      { value: 'all', label: 'All' },
                    ]}
                    value={allRoutes}
                    onChange={(v) => setAllRoutes(v as 'open' | 'all')}
                    data-testid="routes-toggle"
                  />
                </Group>
                <Select
                  comboboxProps={{ keepMounted: false }}
                  size="xs"
                  mb="xs"
                  aria-label="Route"
                  data={m.routes.map((r) => ({
                    value: String(r.id),
                    label: `${r.name}${r.open ? ' (open)' : ''}`,
                  }))}
                  value={currentRoute ? String(currentRoute.id) : null}
                  onChange={(v) => v !== null && setRouteId(Number(v))}
                  allowDeselect={false}
                  data-testid="route-select"
                />
                {currentRoute ? (
                  <>
                    {routeHeat && (
                      <Group justify="space-between" mb="xs" data-testid="route-heat">
                        <Text size="sm">
                          Heat{' '}
                          <ExplainButton
                            label="route heat"
                            testId="explain-route-heat"
                            onClick={() => setRouteHeatOpen(true)}
                          />
                        </Text>
                        <HeatBand band={routeHeat} testId="route-heat-band" />
                      </Group>
                    )}
                    {routeHeatOpen && routeHeat && (
                      <HeatExplainDrawer
                        slug={slug}
                        target={{ kind: 'route', id: currentRoute.id }}
                        title={`Heat: ${currentRoute.name}`}
                        onClose={() => setRouteHeatOpen(false)}
                      />
                    )}
                    <RoutePanel
                      key={currentRoute.id}
                      slug={slug}
                      route={currentRoute}
                      crews={crews}
                    />
                  </>
                ) : (
                  <Text size="sm" c="dimmed">
                    {routes.isPending ? 'Loading…' : 'No route selected.'}
                  </Text>
                )}
              </Card>
              <Card withBorder>
                <Text size="sm" fw={600} mb={6}>
                  Legend
                </Text>
                <Text size="xs" style={{ color: 'var(--tst-good)' }}>
                  ● yours (the ring is control, 0-100)
                </Text>
                <Text size="xs" style={{ color: 'var(--tst-warn)' }}>
                  ● your claim, contested until control passes the threshold
                </Text>
                <Text size="xs" c="dimmed">
                  ● unaligned
                </Text>
                <Text size="xs" style={{ color: CONTESTED }}>
                  ◌ contested
                </Text>
                <Text size="xs" style={{ color: AT_WAR }} data-testid="legend-war">
                  ○ fought over in a war
                </Text>
                {rivalsOnMap.map(([id, name]) => (
                  <Text
                    key={id}
                    size="xs"
                    style={{ color: rivalColour(id) }}
                    data-testid="legend-rival"
                  >
                    ● {name}
                  </Text>
                ))}
                {(alliances.data?.alliances ?? []).map((a) => (
                  <Text key={a.id} size="xs" c="dimmed" data-testid="legend-alliance">
                    ⚭ {a.a} and {a.b} are allied
                  </Text>
                ))}
                <Text size="xs" c="dimmed" mt={6}>
                  ● district · ◆ crossing · ■ port · ○ corridor segment
                </Text>
                <Text size="xs" style={{ color: 'var(--tst-accent)' }} mt={6}>
                  ━ open route · ╍ direct (air) or not run
                </Text>
                <Text size="xs" c="dimmed" mt={6}>
                  Heat view: plazas you hold or claim shaded by heat band, low to extreme.
                </Text>
                <Text size="xs" c="dimmed" mt={6}>
                  Focus the map, then use the arrow keys; Home and End jump to the first and last
                  plaza.
                </Text>
              </Card>
            </Stack>
          </Group>
          <Card withBorder mt="md" p={0}>
            <DataTable
              table={table}
              label="Plazas"
              rowTestId="plaza-row"
              selectedRowId={current ? String(current.id) : undefined}
              rowProps={(row) => ({
                onClick: () => setSelected(row.id),
                style: { cursor: 'pointer' },
              })}
            />
          </Card>
        </>
      )}
    </>
  );
}
