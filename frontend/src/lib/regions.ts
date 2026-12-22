// PL-M14: words and positions for the world view. Presentation only: every figure comes from the
// API, and a region not entered carries the engine's own estimates.
import type { Region } from './api';

export const STATUS_LABEL: Readonly<Record<Region['status'], string>> = {
  entered: 'Present',
  trading: 'Trading through',
  unentered: 'Not entered',
};

/** A share as whole points: "38%" when known, "about 30–40%" when it is an estimate. */
export function shareLabel(low: number, high: number): string {
  const [a, b] = [Math.round(low / 100), Math.round(high / 100)];
  return a === b ? `${a}%` : `about ${a}–${b}%`;
}

/** What a region's node says to a screen reader. */
export function regionLabel(r: Region): string {
  const parts = [r.name, STATUS_LABEL[r.status], `you hold ${r.held} of ${r.plazas} plazas`];
  const top = r.holders[0];
  if (top)
    parts.push(`largest holder ${top.name}, ${shareLabel(top.share_low_bp, top.share_high_bp)}`);
  if (r.traffic) parts.push(`traffic ${r.traffic}, an estimate`);
  if (r.wars > 0) parts.push(`${r.wars} war${r.wars === 1 ? '' : 's'}`);
  return parts.join(', ');
}

const COUNTRIES: Readonly<Record<string, string>> = {
  MX: 'Mexico',
  US: 'United States',
  CO: 'Colombia',
  PE: 'Peru',
  BO: 'Bolivia',
  EC: 'Ecuador',
  CR: 'Costa Rica',
  GT: 'Guatemala',
  PA: 'Panama',
  HN: 'Honduras',
  JM: 'Jamaica',
  DO: 'Dominican Republic',
};
export const countryName = (code: string) => COUNTRIES[code] ?? code;
