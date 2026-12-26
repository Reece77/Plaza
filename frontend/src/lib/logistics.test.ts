import { describe, expect, it } from 'vitest';
import { formatMoney } from '../core/lib/format';
import { cargoLabel, outcomeOf, OUTCOMES, shownValue, STATUS } from './logistics';
import { SCREENS } from './nav';

describe('shownValue', () => {
  it('formats each unit a route Explain uses', () => {
    expect(shownValue(12345, 'cents')).toBe(formatMoney(12345));
    expect(shownValue(250, 'bp')).toBe('2.5%');
    expect(shownValue(-300, 'bp')).toBe('-3.0%');
    expect(shownValue(40, 'lots')).toBe('40 lots');
    expect(shownValue(1, 'months')).toBe('1 month');
    expect(shownValue(0, 'months')).toBe('0 months');
    expect(shownValue(8, 'count')).toBe('8');
  });
});

describe('outcomes and statuses', () => {
  it('names every outcome the engine reports, as a result', () => {
    expect(Object.keys(OUTCOMES).sort()).toEqual(
      ['arrived', 'delayed', 'partly_seized', 'seized', 'stolen'].sort(),
    );
    expect(outcomeOf('delayed').label).toBe('Arrived late');
    expect(outcomeOf('unknown')).toEqual({ label: 'unknown', color: 'gray' });
  });

  it('marks every plaza status on a path', () => {
    expect(Object.keys(STATUS).sort()).toEqual(['held', 'neutral', 'rival', 'unaligned']);
  });
});

describe('cargoLabel', () => {
  it('shows lots of a product or cash', () => {
    expect(cargoLabel({ kind: 'cargo', product: 'cannabis', lots: 35, cents: 0 })).toBe(
      '35 lots cannabis',
    );
    expect(cargoLabel({ kind: 'cash', product: '', lots: 0, cents: 700000 })).toBe(
      `Cash ${formatMoney(700000)}`,
    );
  });
});

describe('nav', () => {
  it('appends Shipments tenth, after Books, so earlier hotkeys keep their numbers', () => {
    expect(SCREENS.map((s) => s.path)).toEqual([
      '',
      'territory',
      'people',
      'recruitment',
      'organisation',
      'supply',
      'sites',
      'markets',
      'books',
      'shipments',
      'council', // PL-M6, appended eleventh after Shipments
      'heat', // PL-M5a, appended twelfth after Council
      'investigations', // PL-M5b, appended after Heat
      'influence', // PL-M16, after Investigations
      'agency', // PL-M5b
      'rivals', // PL-M7a, appended after Agency
      'news',
      'history',
      'inbox', // PL-M8, appended after History
      'statistics', // PL-M9d, appended after the Inbox
      'automation', // PL-M17, appended after Statistics
      'leader', // PL-M18, appended after Automation
      'family',
      'research', // PL-M11, appended after Automation
      'legitimacy', // PL-M19, appended after Research
      'sitdowns', // PL-M15, appended after Legitimacy
    ]);
  });
});
