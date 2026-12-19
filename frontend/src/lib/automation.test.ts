import { describe, expect, it } from 'vitest';
import type { AutomationArea, AutomationKpi } from './api';
import {
  centsToDollars,
  dollarsToCents,
  fitColor,
  kpiTrend,
  kpiValue,
  lastMonthLabel,
  runByLabel,
} from './automation';

const kpi = (over: Partial<AutomationKpi>): AutomationKpi => ({
  key: 'k',
  label: 'K',
  value: 0,
  previous: null,
  unit: 'count',
  text: '',
  ...over,
});

const area = (over: Partial<AutomationArea>): AutomationArea => ({
  key: 'production',
  label: 'Production',
  does: '',
  status: 'manual',
  cannot_reason: null,
  owner: null,
  candidates: [],
  limit_cents: 500000,
  monthly_cap_cents: 1500000,
  priority: 5,
  answer_events: true,
  energy: 30,
  guardrails: [],
  decisions_last_month: 0,
  committed_last_month_cents: 0,
  no_time_last_month: false,
  over_budget_last_month: false,
  proposals_waiting: 0,
  kpis: [],
  record: [],
  ...over,
});

const owner = {
  id: 2,
  name: 'Ana Lima',
  role: 'Cell leader',
  seat: null,
  fit: 'fair',
  owner_kind: 'lead' as const,
  energy_used: 30,
};

describe('automation display', () => {
  it('colours the displayed fit bands and nothing else', () => {
    expect(fitColor('weak')).toBe('red');
    expect(fitColor('strong')).toBe('green');
    expect(fitColor('unknown')).toBe('gray');
  });

  it('formats each KPI unit from the API', () => {
    expect(kpiValue(kpi({ unit: 'money', value: 123456 }))).toBe('$1,234.56');
    expect(kpiValue(kpi({ unit: 'pct', value: 1250 }))).toBe('12.50%');
    expect(kpiValue(kpi({ unit: 'band', value: 2, text: 'high' }))).toBe('high');
    expect(kpiValue(kpi({ unit: 'count', value: 7 }))).toBe('7');
  });

  it('shows a trend only against a different previous month', () => {
    expect(kpiTrend(kpi({ value: 3, previous: null }))).toBe('');
    expect(kpiTrend(kpi({ value: 3, previous: 3 }))).toBe('');
    expect(kpiTrend(kpi({ value: 4, previous: 3 }))).toBe('▲');
    expect(kpiTrend(kpi({ value: 2, previous: 3 }))).toBe('▼');
  });

  it('names the owner of an automated area only', () => {
    expect(runByLabel(undefined)).toBeNull();
    expect(runByLabel(area({}))).toBeNull();
    expect(runByLabel(area({ status: 'automated', owner }))).toBe('Run by Ana Lima');
  });

  it('converts whole dollars and cents both ways', () => {
    expect(dollarsToCents(5000)).toBe(500000);
    expect(centsToDollars(500099)).toBe(5000);
  });

  it("words last month's work", () => {
    expect(lastMonthLabel(area({}))).toBe('');
    expect(
      lastMonthLabel(
        area({
          status: 'automated',
          owner,
          decisions_last_month: 1,
          committed_last_month_cents: 25000,
          no_time_last_month: true,
        }),
      ),
    ).toBe('1 decision, $250.00 committed, no time for everything');
  });
});
