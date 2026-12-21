import { describe, expect, it } from 'vitest';
import { formatMoney } from '../core/lib/format';
import { levelOptions, reachBandColour, reachValue, toTarget } from './influence';

describe('reachValue', () => {
  it('formats each unit an influence Explain uses', () => {
    expect(reachValue(4500000, 'cents')).toBe(formatMoney(4500000));
    expect(reachValue(2000, 'bp')).toBe('20.0%');
    expect(reachValue(1, 'months')).toBe('1 month');
    expect(reachValue(12, 'months')).toBe('12 months');
    expect(reachValue(3, 'level')).toBe('level 3');
    expect(reachValue(2, 'count')).toBe('2');
    expect(reachValue(0, 'label', 'moderate')).toBe('moderate');
  });
});

describe('bands and levels', () => {
  it('colours each band, unknown as none', () => {
    expect(['none', 'low', 'moderate', 'high'].map(reachBandColour)).toEqual([
      'gray',
      'yellow',
      'orange',
      'red',
    ]);
    expect(reachBandColour('other')).toBe('gray');
  });

  it('offers every level the API labels, by index', () => {
    expect(levelOptions(['None', 'Contacts'])).toEqual([
      { value: '0', label: '0 — None' },
      { value: '1', label: '1 — Contacts' },
    ]);
  });

  it('says when a line is at its target', () => {
    expect(toTarget(0)).toBe('at target');
    expect(toTarget(1)).toBe('1 month');
    expect(toTarget(5)).toBe('5 months');
  });
});
