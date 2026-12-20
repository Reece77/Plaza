// PL-M7a: labels and sort ranks for the rivals screens. Every value comes from the API; these
// only turn its words into labels and an order to sort by.

export const STRENGTH_BANDS = ['weak', 'fair', 'strong', 'dominant'] as const;
export const SIZE_BANDS = ['handful', 'crew', 'network', 'organisation', 'empire'] as const;

const rank = (list: readonly string[], v: string) => Math.max(list.indexOf(v), 0);

export const strengthRank = (low: string, high: string) =>
  rank(STRENGTH_BANDS, low) * 10 + rank(STRENGTH_BANDS, high);
export const sizeRank = (band: string) => rank(SIZE_BANDS, band);

const cap = (s: string) => (s ? s[0].toUpperCase() + s.slice(1) : s);

export function strengthLabel(low: string, high: string): string {
  return low === high ? cap(low) : `${cap(low)} to ${high}`;
}

const ACTION_LABEL: Readonly<Record<string, string>> = {
  expand: 'Expansion',
  take: 'Plaza taken',
  poach: 'Poaching',
  inform: 'Informing',
  go_quiet: 'Going quiet',
  launder: 'Laundering',
  split: 'Split',
  founded: 'Founded',
  collapsed: 'Collapse',
  raided: 'Raid',
  convicted: 'Conviction',
  plea: 'Plea',
  acquitted: 'Acquittal',
  dropped: 'Case dropped',
  war: 'War', // PL-M7b
  contest: 'Contest',
  ally: 'Alliance',
  research: 'Research', // PL-M11
};

export const actionLabel = (a: string) => ACTION_LABEL[a] ?? cap(a.replace(/_/g, ' '));
export const ACTIONS = Object.keys(ACTION_LABEL);

export const kindLabel = (k: string) => (k === 'splinter' ? 'Splinter' : 'Generated');
