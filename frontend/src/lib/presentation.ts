// PL-M9d: the presentation screens' server state and their pure helpers (the Chronicle, the
// downfall page, statistics, achievements, the guide, help, the glossary and scenario starts).
// No game logic: every value comes from the API; helpers only filter, match routes and shape
// rows for the charts and tables.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useSyncExternalStore } from 'react';
import { matchPath } from 'react-router';
import { api, type Schemas } from '../api/client';
import { ApiError } from './api';

export type Chronicle = Schemas['ChronicleOut'];
export type ChronicleEntry = Schemas['ChronicleEntryOut'];
export type Downfall = Schemas['DownfallOut'];
export type Statistics = Schemas['StatisticsOut'];
export type StatMonth = Schemas['MonthOut'];
export type Achievement = Schemas['AchievementOut'];
export type Earned = Schemas['EarnedOut'];
export type Term = Schemas['TermOut'];
export type HelpEntry = Schemas['HelpOut'];
export type Guide = Schemas['GuideOut'];
export type GuideChange = Schemas['GuideIn'];
export type Starts = Schemas['StartsOut'];
export type StartGameBody = Schemas['StartGameIn'];
export type Job = Schemas['JobOut'];

function unwrap<T>(result: { data?: T; error?: unknown }): T {
  if (result.error !== undefined || result.data === undefined) {
    const body = (result.error ?? {}) as { code?: string; message?: string };
    throw new ApiError(body.code ?? 'error', body.message ?? 'The request failed');
  }
  return result.data;
}

// --- hooks ---------------------------------------------------------------------------------------

export interface ChronicleFilter {
  year: number | null;
  category: string | null;
  major: boolean;
}

export const useChronicle = (slug: string, f: ChronicleFilter) =>
  useQuery({
    queryKey: ['chronicle', slug, f.year, f.category, f.major],
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/history/chronicle', {
          params: {
            path: { slug },
            query: {
              year: f.year ?? undefined,
              category: f.category ?? undefined,
              major: f.major,
            },
          },
        }),
      ),
  });

export const useDownfall = (slug: string, enabled = true) =>
  useQuery({
    queryKey: ['downfall', slug],
    enabled,
    retry: false,
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/downfall', { params: { path: { slug } } })),
  });

export const useStatistics = (slug: string) =>
  useQuery({
    queryKey: ['statistics', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/statistics', { params: { path: { slug } } })),
  });

export const useProfile = () =>
  useQuery({
    queryKey: ['profile'],
    queryFn: async () => unwrap(await api.GET('/api/profile')),
  });

export const useAchievements = () =>
  useQuery({
    queryKey: ['achievements'],
    queryFn: async () => unwrap(await api.GET('/api/profile/achievements')),
  });

export function useMarkSeen() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (keys: string[]) =>
      unwrap(await api.POST('/api/profile/achievements/seen', { body: { keys } })),
    onSuccess: (data) => {
      client.setQueryData(['achievements'], data);
      void client.invalidateQueries({ queryKey: ['profile'] });
    },
  });
}

export const useGlossary = () =>
  useQuery({
    queryKey: ['glossary'],
    staleTime: Infinity,
    queryFn: async () => unwrap(await api.GET('/api/glossary')),
  });

export const useHelp = () =>
  useQuery({
    queryKey: ['help'],
    staleTime: Infinity,
    queryFn: async () => unwrap(await api.GET('/api/help')),
  });

export const useGuide = (slug: string) =>
  useQuery({
    queryKey: ['guide', slug],
    enabled: slug !== '',
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/guide', { params: { path: { slug } } })),
  });

export function usePutGuide(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: GuideChange) =>
      unwrap(await api.PUT('/api/saves/{slug}/guide', { params: { path: { slug } }, body })),
    onSuccess: (data) => client.setQueryData(['guide', slug], data),
  });
}

export const useStarts = () =>
  useQuery({
    queryKey: ['starts'],
    queryFn: async () => unwrap(await api.GET('/api/starts')),
  });

export function useStartGame() {
  return useMutation({
    mutationFn: async (body: StartGameBody) => unwrap(await api.POST('/api/saves/start', { body })),
  });
}

export const useJob = (jobId: number | null) =>
  useQuery({
    queryKey: ['job', jobId],
    enabled: jobId !== null,
    refetchInterval: (q) => (q.state.data?.status === 'running' ? 1000 : false),
    queryFn: async () =>
      unwrap(await api.GET('/api/jobs/{job_id}', { params: { path: { job_id: jobId ?? 0 } } })),
  });

/** After a month or an answer: what the presentation screens read again. */
export function invalidatePresentation(
  client: ReturnType<typeof useQueryClient>,
  slug: string,
): void {
  for (const key of ['chronicle', 'statistics', 'guide', 'downfall']) {
    void client.invalidateQueries({ queryKey: [key, slug] });
  }
  void client.invalidateQueries({ queryKey: ['profile'] });
  void client.invalidateQueries({ queryKey: ['achievements'] });
}

// --- the achievement toast and the help drawer: tiny stores ---------------------------------------

type Listener = () => void;

function store<T>(initial: T) {
  let value = initial;
  const listeners = new Set<Listener>();
  return {
    get: () => value,
    set: (next: T) => {
      value = next;
      listeners.forEach((l) => l());
    },
    subscribe: (l: Listener) => {
      listeners.add(l);
      return () => listeners.delete(l);
    },
  };
}

const toasts = store<Earned[]>([]);
const help = store<boolean>(false);

/** Queue achievements for the toast (from an advance or an answer response). */
export function announce(earned: readonly Earned[] | undefined): void {
  if (earned && earned.length > 0) toasts.set([...toasts.get(), ...earned]);
}

export function dismissToast(key: string): void {
  toasts.set(toasts.get().filter((e) => e.key !== key));
}

export const useToasts = () => useSyncExternalStore(toasts.subscribe, toasts.get);

export const openHelp = () => help.set(true);
export const closeHelp = () => help.set(false);
export const toggleHelp = () => help.set(!help.get());
export const useHelpOpen = () => useSyncExternalStore(help.subscribe, help.get);

// --- pure helpers -------------------------------------------------------------------------------

/** The help entry for a location: the entry whose route matches the path exactly. */
export function helpFor(pathname: string, entries: readonly HelpEntry[]): HelpEntry | null {
  const path = pathname.length > 1 ? pathname.replace(/\/+$/, '') : pathname;
  return entries.find((e) => matchPath({ path: e.path, end: true }, path) !== null) ?? null;
}

/** The game's slug when the location is inside a game, else null. */
export function gameSlug(pathname: string): string | null {
  return matchPath({ path: '/game/:slug', end: false }, pathname)?.params.slug ?? null;
}

/** Glossary terms matching a search over the term and its definition (case ignored). */
export function searchTerms(terms: readonly Term[], query: string): Term[] {
  const q = query.trim().toLowerCase();
  if (q === '') return [...terms];
  return terms.filter(
    (t) => t.term.toLowerCase().includes(q) || t.definition.toLowerCase().includes(q),
  );
}

/** Chronicle entries grouped by year, oldest first. */
export function byYear(entries: readonly ChronicleEntry[]): [number, ChronicleEntry[]][] {
  const out = new Map<number, ChronicleEntry[]>();
  for (const e of entries) out.set(e.year, [...(out.get(e.year) ?? []), e]);
  return [...out.entries()];
}

/** The build's progress line. */
export function jobLabel(job: Job): string {
  if (job.status === 'done') return 'Built.';
  if (job.status === 'failed') return job.message ?? 'The build failed.';
  const seed = job.seed === null ? '' : ` (seed ${job.seed})`;
  return `Playing month ${job.month} of ${job.months}${seed}`;
}

/** Earned first, then locked; secret ones last. */
export function sortAchievements(rows: readonly Achievement[]): Achievement[] {
  const rank = (a: Achievement) => (a.earned ? 0 : a.secret ? 2 : 1);
  return [...rows].sort((a, b) => rank(a) - rank(b));
}

/** The guide step to show, or null when every step is settled. */
export function currentStep(guide: Guide): Guide['steps'][number] | null {
  return guide.current === null ? null : (guide.steps[guide.current] ?? null);
}

export type ChartRow = Record<string, number | string | null>;

/** One chart row a month: the month's label and each numeric series, keyed for the chart. */
export function monthRows(months: readonly StatMonth[]): ChartRow[] {
  return months.map((m) => {
    const row: ChartRow = {
      label: m.date_label,
      members: m.members,
      plazas_held: m.plazas_held,
      plazas_contested: m.plazas_contested,
      heat_band: m.heat_band,
      press_band: m.press_band,
      dirty_cash: m.dirty_cash_cents, // cents, shown with formatMoneyShort
      clean_cash: m.clean_cash_cents,
      plaza_tax: m.plaza_tax_cents,
    };
    for (const r of m.revenue) row[`revenue.${r.product}`] = r.cents;
    return row;
  });
}

/** Products that sold in any month (the revenue chart's series). */
export function soldProducts(s: Statistics): Statistics['products'] {
  const sold = new Set(s.months.flatMap((m) => m.revenue.filter((r) => r.cents > 0)));
  const keys = new Set([...sold].map((r) => r.product));
  return s.products.filter((p) => keys.has(p.key));
}

/** Rival series on one month axis: each rival's shown strength range as band positions
 *  (0 weak .. 3 dominant) and plazas held, keyed by rival id; null where not recorded. */
export function rivalRows(s: Statistics): ChartRow[] {
  const turns = [...new Set(s.rivals.flatMap((r) => r.points.map((p) => p.turn)))].sort(
    (a, b) => a - b,
  );
  const labels = new Map<number, string>();
  for (const r of s.rivals) for (const p of r.points) labels.set(p.turn, p.date_label);
  return turns.map((turn) => {
    const row: ChartRow = { label: labels.get(turn) ?? '' };
    for (const r of s.rivals) {
      const p = r.points.find((x) => x.turn === turn);
      const low = p?.strength_low ? s.strength_bands.indexOf(p.strength_low) : -1;
      const high = p?.strength_high ? s.strength_bands.indexOf(p.strength_high) : -1;
      row[`low.${r.rival_id}`] = low >= 0 ? low : null;
      row[`high.${r.rival_id}`] = high >= 0 ? high : null;
      row[`plazas.${r.rival_id}`] = p ? p.plazas : null;
    }
    return row;
  });
}

/** Statistics' range selector: all months, or the last 10, 3 or 1 years. */
export const STAT_RANGES = [
  { value: 'all', label: 'All', months: null },
  { value: '120', label: '10 years', months: 120 },
  { value: '36', label: '3 years', months: 36 },
  { value: '12', label: '1 year', months: 12 },
] as const;

/** `s` cut to its last `months` months (rivals' points from the same first month); the
 *  December comparison is kept whole. */
export function lastMonths(s: Statistics, months: number | null): Statistics {
  if (months === null || s.months.length <= months) return s;
  const kept = s.months.slice(-months);
  const first = kept[0]?.turn ?? 0;
  return {
    ...s,
    months: kept,
    rivals: s.rivals.map((r) => ({ ...r, points: r.points.filter((p) => p.turn >= first) })),
  };
}
