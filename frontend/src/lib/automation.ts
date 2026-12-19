// PL-M17: the Automation screen's labels and colours. It formats only: every fit band, figure,
// reason and record comes from the API (hidden values never reach the front end).
import { formatBpPercent, formatMoney } from '../core/lib/format';
import type { AutomationArea, AutomationData, AutomationKpi } from './api';

/** The displayed fit band's colour (the bands are the seats' displayed ones). */
export const FIT_COLOR: Readonly<Record<string, string>> = {
  weak: 'red',
  fair: 'yellow',
  good: 'teal',
  strong: 'green',
};

export function fitColor(fit: string): string {
  return FIT_COLOR[fit] ?? 'gray';
}

/** A KPI's value as the player reads it: money, a percentage, a band's name or a count. */
export function kpiValue(kpi: AutomationKpi): string {
  switch (kpi.unit) {
    case 'money':
      return formatMoney(kpi.value);
    case 'pct':
      return formatBpPercent(kpi.value);
    case 'band':
      return kpi.text;
    default:
      return String(kpi.value);
  }
}

/** Up, down or level against the month before (no colour judgement: the API names the KPI). */
export function kpiTrend(kpi: AutomationKpi): '▲' | '▼' | '' {
  if (kpi.previous === null || kpi.previous === undefined || kpi.previous === kpi.value) return '';
  return kpi.value > kpi.previous ? '▲' : '▼';
}

export function areaOf(data: AutomationData | undefined, key: string): AutomationArea | undefined {
  return data?.areas.find((a) => a.key === key);
}

/** "Run by Ana Lima" for an automated area, null while the player runs it. */
export function runByLabel(area: AutomationArea | undefined): string | null {
  if (!area || area.status !== 'automated' || !area.owner) return null;
  return `Run by ${area.owner.name}`;
}

/** Whole dollars typed in a limit box, to the cents the API takes. */
export function dollarsToCents(dollars: number): number {
  return Math.round(dollars) * 100;
}

export function centsToDollars(cents: number): number {
  return Math.floor(cents / 100);
}

/** What last month cost the owner, in words; '' when they did nothing. */
export function lastMonthLabel(area: AutomationArea): string {
  if (area.status !== 'automated') return '';
  const parts = [
    `${area.decisions_last_month} decision${area.decisions_last_month === 1 ? '' : 's'}`,
  ];
  if (area.committed_last_month_cents > 0) {
    parts.push(`${formatMoney(area.committed_last_month_cents)} committed`);
  }
  if (area.no_time_last_month) parts.push('no time for everything');
  if (area.over_budget_last_month) parts.push('held at the monthly cap');
  return parts.join(', ');
}
