// PL-M11: the Research screen's labels and colours. It formats only: every status, range and
// Explain value comes from the API.
import { formatMoney } from '../core/lib/format';
import type { ResearchNode } from './api';

const STATUS_LABEL: Readonly<Record<ResearchNode['status'], string>> = {
  known: 'Known',
  running: 'Running',
  stopped: 'Stopped',
  available: 'Available',
  locked: 'Locked',
};

const STATUS_COLOR: Readonly<Record<ResearchNode['status'], string>> = {
  known: 'teal',
  running: 'blue',
  stopped: 'yellow',
  available: 'grape',
  locked: 'gray',
};

export const statusLabel = (s: ResearchNode['status']) => STATUS_LABEL[s];
export const statusColor = (s: ResearchNode['status']) => STATUS_COLOR[s];

export function monthsLeftLabel(lo: number, hi: number): string {
  if (hi <= 0) return 'Completes this month';
  const unit = hi === 1 ? 'month' : 'months';
  return lo === hi ? `${hi} ${unit} left` : `${lo}-${hi} ${unit} left`;
}

/** An Explain value in its unit: bp as a percentage (signed for a modifier), cents as money,
 * levels plainly. */
export function explainValue(value: number, unit: string, signed = true): string {
  if (unit === 'cents') return formatMoney(value);
  if (unit === 'bp') {
    const pct = (value / 100).toFixed(1).replace(/\.0$/, '');
    return signed && value > 0 ? `+${pct}%` : `${pct}%`;
  }
  if (unit === 'level') return `level ${value}`;
  if (unit === 'months') return `${value} ${value === 1 ? 'month' : 'months'}`;
  return String(value);
}
