// PL-M12: labels for precursor eras and the substitution race. Formatting only.
import type { SupplyChain } from './api';

type Control = NonNullable<SupplyChain['nodes'][number]['era']>['controls'][number];
type RaceRow = SupplyChain['race'][number]['rows'][number];

export const ERA_LABEL = {
  unlisted: 'Unlisted',
  listed: 'Listed',
  tightened: 'Tightened',
} as const;
export const ERA_COLOUR = { unlisted: 'gray', listed: 'yellow', tightened: 'red' } as const;
export const RACE_LABEL = {
  open: 'Open',
  researching: 'Researching',
  can_start: 'Can start',
  not_yet: 'Not yet',
} as const;
export const RACE_COLOUR = {
  open: 'teal',
  researching: 'blue',
  can_start: 'yellow',
  not_yet: 'gray',
} as const;

/** What a control adds, or that it is already in the base values. */
export function controlEffect(c: Control): string {
  const parts = [
    c.cost_bp ? `cost +${c.cost_bp / 100}%` : '',
    c.risk_bp ? `scheduling risk +${c.risk_bp / 100} points` : '',
    c.tracking ? `tracking +${c.tracking}` : '',
  ].filter(Boolean);
  if (parts.length === 0) return 'Already in the base values';
  return `${c.kind === 'listing' ? 'Listing' : 'Tightening'}: ${parts.join(', ')}`;
}

/** Who was first through, and what is left of your own lead. */
export function firstLine(r: RaceRow): string {
  if (!r.first) return '';
  const who = r.first.you ? 'you' : r.first.name;
  const left = r.lead_months > 0 ? ` (${r.lead_months} months of lead left)` : '';
  return `; first through: ${who}, ${r.first.date_label}${left}`;
}
