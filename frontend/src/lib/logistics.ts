// PL-M3c: formatting shared by the Shipments screen and the route panel. Words and units
// only: every value comes from the API.
import { formatMoney } from '../core/lib/format';

/** A route Explain line's value in its unit. */
export function shownValue(value: number, unit: string): string {
  if (unit === 'cents') return formatMoney(value);
  if (unit === 'bp') return `${(value / 100).toFixed(1)}%`;
  if (unit === 'lots') return `${value} lots`;
  if (unit === 'months') return value === 1 ? '1 month' : `${value} months`;
  return String(value);
}

/** Who holds a plaza on a route's path, as the panel shows it. */
export const STATUS: Readonly<Record<string, { label: string; color: string }>> = {
  held: { label: 'held', color: 'green' },
  neutral: { label: 'claimed or contested', color: 'yellow' },
  unaligned: { label: 'toll', color: 'gray' },
  rival: { label: "a rival's toll", color: 'grape' }, // PL-M7a
};

/** A named shipment's outcome in words: a result, never a scene (ADR PL-0008). */
export const OUTCOMES: Readonly<Record<string, { label: string; color: string }>> = {
  arrived: { label: 'Arrived', color: 'green' },
  delayed: { label: 'Arrived late', color: 'yellow' },
  partly_seized: { label: 'Partly seized', color: 'orange' },
  seized: { label: 'Seized', color: 'red' },
  stolen: { label: 'Stolen', color: 'red' },
};

export function outcomeOf(outcome: string): { label: string; color: string } {
  return OUTCOMES[outcome] ?? { label: outcome, color: 'gray' };
}

/** What a consignment carries: lots of a product, or cash. */
export function cargoLabel(row: { kind: string; product: string; lots: number; cents: number }) {
  return row.kind === 'cash' ? `Cash ${formatMoney(row.cents)}` : `${row.lots} lots ${row.product}`;
}
