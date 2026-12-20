// PL-M16: influence's formatting (spec 13.5 and 17; ADR PL-0016). Levels, costs, points and bands
// come from the API; this file only turns them into words and colours, and computes nothing.
import { formatMoney } from '../core/lib/format';

/** An Explain line's value in its unit. A 'label' line carries its words in `text`. */
export function reachValue(value: number, unit: string, text = ''): string {
  switch (unit) {
    case 'cents':
      return formatMoney(value);
    case 'bp':
      return `${(value / 100).toFixed(1)}%`;
    case 'months':
      return value === 1 ? '1 month' : `${value} months`;
    case 'level':
      return `level ${value}`;
    case 'label':
      return text;
    default:
      return String(value);
  }
}

/** A band's colour: none grey, then yellow, orange and red as it rises. */
export function reachBandColour(band: string): string {
  switch (band) {
    case 'high':
      return 'red';
    case 'moderate':
      return 'orange';
    case 'low':
      return 'yellow';
    default:
      return 'gray';
  }
}

/** The level a dialog offers, as "2 — Label", from the API's labels (index = level). */
export function levelOptions(labels: readonly string[]): { value: string; label: string }[] {
  return labels.map((label, level) => ({ value: String(level), label: `${level} — ${label}` }));
}

/** Months to the target in words, or "at target". */
export function toTarget(months: number): string {
  if (months <= 0) return 'at target';
  return months === 1 ? '1 month' : `${months} months`;
}
