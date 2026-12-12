import { describe, expect, it } from 'vitest';
import {
  announce,
  byYear,
  currentStep,
  dismissToast,
  gameSlug,
  helpFor,
  jobLabel,
  lastMonths,
  monthRows,
  rivalRows,
  searchTerms,
  soldProducts,
  sortAchievements,
  type Achievement,
  type ChronicleEntry,
  type Guide,
  type HelpEntry,
  type Job,
  type Statistics,
  type StatMonth,
  type Term,
} from './presentation';

const help = (key: string, path: string): HelpEntry => ({
  key,
  title: key,
  path,
  shows: '',
  decide: '',
  terms: [],
});
const ENTRIES = [
  help('menu', '/'),
  help('glossary', '/glossary'),
  help('overview', '/game/:slug'),
  help('people', '/game/:slug/people'),
  help('person', '/game/:slug/people/:personId'),
];

describe('helpFor', () => {
  it('matches each route exactly', () => {
    expect(helpFor('/', ENTRIES)?.key).toBe('menu');
    expect(helpFor('/glossary', ENTRIES)?.key).toBe('glossary');
    expect(helpFor('/game/dev', ENTRIES)?.key).toBe('overview');
    expect(helpFor('/game/dev/', ENTRIES)?.key).toBe('overview');
    expect(helpFor('/game/dev/people', ENTRIES)?.key).toBe('people');
    expect(helpFor('/game/dev/people/12', ENTRIES)?.key).toBe('person');
    expect(helpFor('/nowhere', ENTRIES)).toBeNull();
  });
  it('finds the game slug', () => {
    expect(gameSlug('/game/dev/people')).toBe('dev');
    expect(gameSlug('/saves')).toBeNull();
  });
});

describe('searchTerms', () => {
  const terms: Term[] = [
    {
      key: 'mandate',
      term: 'Mandate',
      definition: 'The council backs you.',
      screens: [],
      related: [],
    },
    {
      key: 'plaza',
      term: 'Plaza',
      definition: 'A place the organisation holds.',
      screens: [],
      related: [],
    },
  ];
  it('searches terms and definitions, case ignored', () => {
    expect(searchTerms(terms, 'MANDATE').map((t) => t.key)).toEqual(['mandate']);
    expect(searchTerms(terms, 'holds').map((t) => t.key)).toEqual(['plaza']);
    expect(searchTerms(terms, '  ')).toHaveLength(2);
  });
});

const entry = (year: number, turn: number): ChronicleEntry => ({
  turn,
  date_label: '',
  year,
  category: 'growth',
  headline: '',
  major: false,
  link_kind: null,
  link_id: null,
  before_handover: false,
});

describe('byYear', () => {
  it('groups oldest first', () => {
    const groups = byYear([entry(2006, 0), entry(2006, 3), entry(2007, 12)]);
    expect(groups.map(([y, e]) => [y, e.length])).toEqual([
      [2006, 2],
      [2007, 1],
    ]);
  });
});

describe('jobLabel', () => {
  const job: Job = {
    id: 1,
    kind: 'start',
    status: 'running',
    month: 12,
    months: 48,
    seed: 1001,
    slug: 's',
    code: null,
    message: null,
  };
  it('reads each status', () => {
    expect(jobLabel(job)).toBe('Playing month 12 of 48 (seed 1001)');
    expect(jobLabel({ ...job, status: 'done' })).toBe('Built.');
    expect(jobLabel({ ...job, status: 'failed', message: 'No seed reached it' })).toBe(
      'No seed reached it',
    );
  });
});

describe('sortAchievements', () => {
  const a = (key: string, earned: boolean, secret: boolean): Achievement => ({
    key,
    title: key,
    description: '',
    secret,
    earned,
    save: null,
    date_label: null,
    real_date: null,
    start: null,
    difficulty: null,
    seen: false,
  });
  it('puts earned first and secret last', () => {
    const rows = [a('s', false, true), a('l', false, false), a('e', true, false)];
    expect(sortAchievements(rows).map((x) => x.key)).toEqual(['e', 'l', 's']);
  });
});

describe('currentStep', () => {
  it('reads the current step or none', () => {
    const step = {
      index: 0,
      month: 0,
      date_label: 'Jan 2006',
      title: 't',
      text: '',
      screen: 'overview',
      path: '/game/:slug',
      state: 'open' as const,
      checkable: false,
    };
    const g: Guide = { eligible: true, on: true, skipped: false, current: 0, steps: [step] };
    expect(currentStep(g)?.title).toBe('t');
    expect(currentStep({ ...g, current: null })).toBeNull();
  });
});

const month = (turn: number, revenue: [string, number][]): StatMonth => ({
  turn,
  date_label: `m${turn}`,
  year: 2006,
  before_handover: false,
  members: 9 + turn,
  stage: 1,
  size_band: 'handful',
  plazas_held: 1,
  plazas_contested: 0,
  heat_band: 1,
  press_band: 0,
  dirty_cash_cents: 150,
  clean_cash_cents: 0,
  plaza_tax_cents: 25,
  revenue: revenue.map(([product, cents]) => ({ product, cents })),
});

const STATS: Statistics = {
  products: [
    { key: 'cannabis', name: 'Cannabis' },
    { key: 'cocaine', name: 'Cocaine' },
  ],
  heat_bands: ['low', 'raised', 'high', 'severe', 'extreme'],
  strength_bands: ['weak', 'fair', 'strong', 'dominant'],
  size_bands: ['handful', 'crew', 'network', 'organisation', 'empire'],
  handover_turn: 0,
  months: [
    month(0, [['cannabis', 100]]),
    month(1, [
      ['cannabis', 200],
      ['cocaine', 0],
    ]),
  ],
  rivals: [
    {
      rival_id: 100,
      name: 'Casa',
      points: [
        {
          turn: 0,
          date_label: 'm0',
          size_band: 'crew',
          strength_low: 'fair',
          strength_high: 'strong',
          plazas: 2,
          status: 'active',
        },
        {
          turn: 1,
          date_label: 'm1',
          size_band: 'crew',
          strength_low: null,
          strength_high: null,
          plazas: 3,
          status: 'active',
        },
      ],
    },
  ],
  comparison: [],
};

describe('chart rows', () => {
  it('keeps money in cents and keys revenue by product', () => {
    const rows = monthRows(STATS.months);
    expect(rows[0]).toMatchObject({
      label: 'm0',
      members: 9,
      dirty_cash: 150,
      'revenue.cannabis': 100,
    });
    expect(rows[1]?.['revenue.cocaine']).toBe(0);
  });
  it('cuts to the last months, rivals included, and keeps everything when shorter', () => {
    const cut = lastMonths(STATS, 1);
    expect(cut.months.map((m) => m.turn)).toEqual([1]);
    expect(cut.rivals[0]?.points.map((p) => p.turn)).toEqual([1]);
    expect(lastMonths(STATS, 12)).toBe(STATS);
    expect(lastMonths(STATS, null)).toBe(STATS);
  });
  it('charts only products that sold', () => {
    expect(soldProducts(STATS).map((p) => p.key)).toEqual(['cannabis']);
  });
  it('places rival bands by their order, null where not recorded', () => {
    const rows = rivalRows(STATS);
    expect(rows[0]).toMatchObject({ 'low.100': 1, 'high.100': 2, 'plazas.100': 2 });
    expect(rows[1]).toMatchObject({ 'low.100': null, 'high.100': null, 'plazas.100': 3 });
  });
});

describe('the toast store', () => {
  it('queues and dismisses', () => {
    announce([{ key: 'first_sale', title: 'First sale' }]);
    announce([]);
    dismissToast('first_sale');
    announce(undefined);
  });
});
