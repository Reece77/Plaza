// Sites (spec 7.3, 17; PL-M3b): the organisation's sites in a table, the selected site's last
// month with Explain for output and quality, and the site actions: crew, plan, process family,
// suppliers, upgrade and close, and opening a site in a held plaza. Every number comes from
// the API; refusals come back as the API's messages.
import {
  Alert,
  Badge,
  Button,
  Card,
  Group,
  NumberInput,
  Select,
  Stack,
  Text,
  Title,
} from '@mantine/core';
import { createColumnHelper, useTable } from '@tanstack/react-table';
import { useMemo, useState } from 'react';
import { useParams } from 'react-router';
import { DataTable } from '../components/DataTable';
import { ImportStockCard } from '../components/ImportsPanel';
import { ExplainButton, SiteExplainDrawer } from '../components/SupplyExplain';
import { LoadError, Loading } from '../core/components/ScreenState';
import { formatMoney } from '../core/lib/format';
import {
  useMap,
  useOrganisation,
  useSites,
  useSupplyAction,
  useSupplyChain,
  type Site,
  type SiteExplainKind,
  type SitesData,
  type SupplyActionBody,
  type SupplyChain,
} from '../lib/api';
import { gameTableFeatures, type GameTableFeatures } from '../lib/table';
import { AreaOwner } from '../components/AreaOwner';

const ROOT = '0';
const NONE = 'none';
const pct = (bp: number) => `${Math.round(bp / 100)}%`;
const helper = createColumnHelper<GameTableFeatures, Site>();

type Act = (body: SupplyActionBody) => void;

function Row({ label, value, testId }: { label: string; value: string; testId?: string }) {
  return (
    <Group justify="space-between" wrap="nowrap">
      <Text size="sm" c="dimmed">
        {label}
      </Text>
      <Text size="sm" className="tst-num" ta="right" data-testid={testId}>
        {value}
      </Text>
    </Group>
  );
}

function SitePanel({
  slug,
  site,
  homeId,
  chain,
  units,
  act,
  busy,
}: {
  slug: string;
  site: Site;
  homeId: number;
  chain: SupplyChain | undefined;
  units: { id: number; name: string }[];
  act: Act;
  busy: boolean;
}) {
  const [explain, setExplain] = useState<SiteExplainKind | null>(null);
  const nextTier = site.next_tier;
  const [plan, setPlan] = useState<number>(site.plan_pct);
  const crewOptions = [
    { value: NONE, label: 'No crew' },
    ...(site.plaza_id === homeId ? [{ value: ROOT, label: 'The root (members in no unit)' }] : []),
    ...units.map((u) => ({ value: String(u.id), label: u.name })),
  ];
  const suppliersFor = (accepts: string[]) =>
    (chain?.nodes ?? [])
      .filter((n) => accepts.includes(n.key))
      .flatMap((n) =>
        n.suppliers
          .filter((s) => s.trading)
          .map((s) => ({ value: String(s.id), label: `${s.name} (${n.name})` })),
      );
  return (
    <Stack gap={6}>
      <Text fw={600} size="lg" data-testid="site-name">
        Site {site.id}: {site.product_name}
      </Text>
      <Group gap={6}>
        <Badge variant="light">{site.tier_name}</Badge>
        <Badge variant="light" color="gray">
          {site.plaza_name}
        </Badge>
      </Group>
      <Row label="Process family" value={site.family_name} />
      <Row label="Capacity a month" value={`${site.capacity_lots} lots`} />
      <Row label="Quality ceiling" value={pct(site.quality_ceiling_bp)} />
      <Row
        label="Crew"
        value={`${site.crew_label ?? 'None'} (${site.crew_weight.toFixed(2)} of ${site.crew_needed.toFixed(2)})`}
        testId="site-crew"
      />
      <Row label="Running cost a month" value={formatMoney(site.running_cents)} />
      <Row label="Footprint · detectability" value={`${site.footprint} · ${site.detectability}`} />
      <Row label="Book value" value={formatMoney(site.book_value_cents)} />
      <Text size="sm" fw={600} mt="xs">
        Last month
      </Text>
      {site.produced ? (
        <>
          <Group justify="space-between" wrap="nowrap">
            <Text size="sm" c="dimmed">
              Output{' '}
              <ExplainButton
                label="output"
                onClick={() => setExplain('output')}
                testId="explain-site-output"
              />
            </Text>
            <Text size="sm" className="tst-num" data-testid="site-output">
              {site.output_lots} lots
            </Text>
          </Group>
          <Group justify="space-between" wrap="nowrap">
            <Text size="sm" c="dimmed">
              Quality{' '}
              <ExplainButton
                label="quality"
                onClick={() => setExplain('quality')}
                testId="explain-site-quality"
              />
            </Text>
            <Text size="sm" className="tst-num" data-testid="site-quality">
              {pct(site.quality_bp)} ({site.quality_tier})
            </Text>
          </Group>
          <Row label="Inputs delivered" value={pct(site.supplied_bp)} />
          <Row label="Supply bought" value={formatMoney(site.supply_cents)} />
        </>
      ) : (
        <Text size="xs" c="dimmed" data-testid="site-not-produced">
          Not worked yet: its first month comes at the next Continue.
        </Text>
      )}
      <Text size="sm" fw={600} mt="xs">
        Run it
      </Text>
      <Select
        label="Crew"
        data={crewOptions}
        value={site.crew_unit_id == null ? NONE : String(site.crew_unit_id)}
        allowDeselect={false}
        disabled={busy}
        onChange={(v) =>
          v &&
          act({
            kind: 'assign_site_crew',
            site_id: site.id,
            unit_id: v === NONE ? null : Number(v),
          })
        }
        data-testid="site-crew-pick"
      />
      <Group align="flex-end" wrap="nowrap">
        <NumberInput
          label="Plan (% of capacity)"
          min={0}
          max={100}
          value={plan}
          onChange={(v) => setPlan(typeof v === 'number' ? v : 0)}
          data-testid="site-plan"
        />
        <Button
          size="xs"
          disabled={busy}
          onClick={() => act({ kind: 'set_site_plan', site_id: site.id, plan_pct: plan })}
          data-testid="site-plan-save"
        >
          Set
        </Button>
      </Group>
      <Select
        label="Process family"
        data={site.families.map((f) => ({
          value: f,
          label: chain?.families.find((x) => x.key === f)?.name ?? f,
        }))}
        value={site.family}
        allowDeselect={false}
        disabled={busy}
        onChange={(v) =>
          v &&
          v !== site.family &&
          act({ kind: 'set_site_plan', site_id: site.id, plan_pct: site.plan_pct, family: v })
        }
        data-testid="site-family"
      />
      {site.inputs.map((input) => (
        <Select
          key={input.slot}
          label={`${input.label}${input.unit_cost_cents != null ? ` · ${formatMoney(input.unit_cost_cents)} a unit` : ''}`}
          data={suppliersFor(input.accepts)}
          value={input.supplier_id == null ? null : String(input.supplier_id)}
          placeholder="No supplier"
          allowDeselect={false}
          disabled={busy}
          onChange={(v) =>
            v &&
            act({
              kind: 'set_site_plan',
              site_id: site.id,
              plan_pct: site.plan_pct,
              suppliers: [{ slot: input.slot, supplier_id: Number(v) }],
            })
          }
          data-testid={`site-supplier-${input.slot}`}
        />
      ))}
      <Group mt="xs">
        {nextTier && (
          <Button
            size="xs"
            variant="light"
            disabled={busy}
            onClick={() => act({ kind: 'upgrade_site', site_id: site.id, tier: nextTier })}
            data-testid="site-upgrade"
          >
            Upgrade ({formatMoney(site.next_tier_cost_cents ?? 0)})
          </Button>
        )}
        <Button
          size="xs"
          variant="light"
          color="red"
          disabled={busy}
          onClick={() => act({ kind: 'close_site', site_id: site.id })}
          data-testid="site-close"
        >
          Close
        </Button>
      </Group>
      {explain && (
        <SiteExplainDrawer
          slug={slug}
          siteId={site.id}
          what={explain}
          onClose={() => setExplain(null)}
        />
      )}
    </Stack>
  );
}

function OpenSiteForm({
  sites,
  plazaName,
  productName,
  act,
  busy,
}: {
  sites: SitesData;
  plazaName: (id: number) => string;
  productName: (key: string) => string;
  act: Act;
  busy: boolean;
}) {
  const [plaza, setPlaza] = useState<string | null>(String(sites.home_plaza_id));
  const [kind, setKind] = useState<string | null>(sites.kinds[0]?.key ?? null);
  const kindOpt = sites.kinds.find((k) => k.key === kind);
  const [product, setProduct] = useState<string | null>(null);
  const [tier, setTier] = useState<string | null>(null);
  const [family, setFamily] = useState<string | null>(null);
  const families = sites.families.filter((f) => f.product === product);
  const tierName = (key: string) => sites.tiers.find((t) => t.key === key);
  return (
    <Stack gap={6} data-testid="open-site-form">
      <Text size="sm" fw={600}>
        Open a site
      </Text>
      <Select
        label="Plaza"
        data={sites.held_plaza_ids.map((id) => ({ value: String(id), label: plazaName(id) }))}
        value={plaza}
        onChange={setPlaza}
        allowDeselect={false}
        data-testid="open-site-plaza"
      />
      <Select
        label="Kind"
        data={sites.kinds.map((k) => ({ value: k.key, label: k.key.replace('_', ' ') }))}
        value={kind}
        onChange={(v) => {
          setKind(v);
          setProduct(null);
          setTier(null);
          setFamily(null);
        }}
        allowDeselect={false}
        data-testid="open-site-kind"
      />
      <Select
        label="Product"
        data={(kindOpt?.products ?? []).map((p) => ({ value: p, label: productName(p) }))}
        value={product}
        onChange={(v) => {
          setProduct(v);
          setFamily(null);
        }}
        allowDeselect={false}
        data-testid="open-site-product"
      />
      <Select
        label="Equipment tier"
        data={(kindOpt?.tiers ?? []).map((t) => {
          const o = tierName(t);
          return {
            value: t,
            label: o ? `${o.name} (${formatMoney(o.setup_cents)})` : t,
          };
        })}
        value={tier}
        onChange={setTier}
        allowDeselect={false}
        data-testid="open-site-tier"
      />
      <Select
        label="Process family"
        data={families.map((f) => ({ value: f.key, label: f.name }))}
        value={family}
        onChange={setFamily}
        allowDeselect={false}
        data-testid="open-site-family"
      />
      <Button
        size="xs"
        disabled={busy || !plaza || !kind || !product || !tier || !family}
        onClick={() => {
          if (plaza && kind && product && tier && family)
            act({
              kind: 'open_site',
              plaza_id: Number(plaza),
              site_kind: kind,
              tier,
              product,
              family,
            });
        }}
        data-testid="open-site-submit"
      >
        Open
      </Button>
    </Stack>
  );
}

export function SitesScreen() {
  const { slug = '' } = useParams();
  const sites = useSites(slug);
  const chain = useSupplyChain(slug);
  const org = useOrganisation(slug);
  const map = useMap(slug);
  const action = useSupplyAction(slug);
  const [selected, setSelected] = useState<number | null>(null);
  const data = useMemo(() => sites.data?.sites ?? [], [sites.data]);
  const columns = useMemo(
    () =>
      helper.columns([
        helper.accessor('id', { header: 'Site' }),
        helper.accessor('plaza_name', { header: 'Plaza' }),
        helper.accessor((s) => s.kind.replace('_', ' '), { id: 'kind', header: 'Kind' }),
        helper.accessor('tier_name', { header: 'Tier' }),
        helper.accessor('product_name', { header: 'Product' }),
        helper.accessor('family_name', { header: 'Family' }),
        helper.accessor((s) => s.crew_label ?? 'None', { id: 'crew', header: 'Crew' }),
        helper.accessor('plan_pct', {
          header: 'Plan',
          cell: ({ getValue }) => <span className="tst-num">{getValue()}%</span>,
        }),
        helper.accessor('output_lots', {
          header: 'Output',
          cell: ({ getValue }) => <span className="tst-num">{getValue()}</span>,
        }),
        helper.accessor('quality_tier', {
          header: 'Quality',
          cell: ({ getValue, row }) => (row.original.produced ? getValue() : '—'),
        }),
      ]),
    [],
  );
  const table = useTable({
    features: gameTableFeatures,
    columns,
    data,
    getRowId: (row) => String(row.id),
  });
  if (sites.isPending) return <Loading />;
  if (!sites.data) return <LoadError title="Sites" error={sites.error} />;
  const current = data.find((s) => s.id === selected) ?? data[0];
  const plazaName = (id: number) =>
    map.data?.plazas.find((p) => p.id === id)?.name ?? `Plaza ${id}`;
  const act: Act = (body) => action.mutate(body);
  return (
    <>
      <AreaOwner slug={slug} area="production" /> {/* PL-M17 */}
      <Title order={2} mb="md">
        Sites
      </Title>
      {action.error && (
        <Alert color="red" mb="md" data-testid="sites-error">
          {action.error.message}
        </Alert>
      )}
      <Group align="flex-start" wrap="nowrap">
        <Card withBorder p={0} style={{ flex: 1 }}>
          <DataTable
            table={table}
            label="Sites"
            rowTestId="site-row"
            empty="No sites. Open one in a plaza you hold."
            selectedRowId={current ? String(current.id) : undefined}
            rowProps={(row) => ({
              onClick: () => setSelected(row.id),
              onKeyDown: (e) => {
                if (e.key === 'Enter') setSelected(row.id);
              },
              tabIndex: 0,
              style: { cursor: 'pointer' },
            })}
          />
        </Card>
        <Stack gap="md" w={340}>
          {current && (
            <Card withBorder data-testid="site-panel">
              <SitePanel
                key={`${current.id}-${current.plan_pct}`}
                slug={slug}
                site={current}
                homeId={sites.data.home_plaza_id}
                chain={chain.data}
                units={(org.data?.units ?? [])
                  .filter((u) => u.kind === 'crew' || u.kind === 'cell')
                  .map((u) => ({ id: u.id, name: u.name }))}
                act={act}
                busy={action.isPending}
              />
            </Card>
          )}
          <Card withBorder>
            <OpenSiteForm
              sites={sites.data}
              plazaName={plazaName}
              productName={(key) => chain.data?.products.find((p) => p.key === key)?.name ?? key}
              act={act}
              busy={action.isPending}
            />
          </Card>
        </Stack>
      </Group>
      <Card withBorder mt="md">
        <ImportStockCard slug={slug} />
      </Card>
    </>
  );
}
