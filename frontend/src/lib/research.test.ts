import { describe, expect, it } from 'vitest';
import { explainValue, monthsLeftLabel, statusLabel } from './research';

describe('research labels', () => {
  it('formats months left as a range', () => {
    expect(monthsLeftLabel(2, 2)).toBe('2 months left');
    expect(monthsLeftLabel(1, 1)).toBe('1 month left');
    expect(monthsLeftLabel(3, 5)).toBe('3-5 months left');
    expect(monthsLeftLabel(0, 0)).toBe('Completes this month');
  });

  it('formats Explain values by unit', () => {
    expect(explainValue(-500, 'bp')).toBe('-5%');
    expect(explainValue(1250, 'bp')).toBe('+12.5%');
    expect(explainValue(3, 'level')).toBe('level 3');
    expect(explainValue(10000, 'bp', false)).toBe('100%');
    expect(explainValue(150000, 'cents')).toBe('$1,500.00');
  });

  it('labels each status', () => {
    expect(statusLabel('locked')).toBe('Locked');
  });
});
