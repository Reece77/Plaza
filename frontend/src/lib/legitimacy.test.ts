import { describe, expect, it } from 'vitest';
import { conditionText, legitimacyValue, riskColour } from './legitimacy';

describe('legitimacy formatting', () => {
  it('writes a value in its unit', () => {
    expect(legitimacyValue(300_000_000, 'cents')).toBe('$3,000,000.00');
    expect(legitimacyValue(1, 'months')).toBe('1 month');
    expect(legitimacyValue(60, 'months')).toBe('60 months');
    expect(legitimacyValue(45, 'pct')).toBe('45%');
    expect(legitimacyValue(0, 'label', 'low')).toBe('low');
    expect(legitimacyValue(3, 'count')).toBe('3');
  });

  it('writes a condition as progress or as its word', () => {
    const wealth = { value: 150_000_000, needed: 300_000_000, unit: 'cents', text: '' };
    expect(conditionText(wealth)).toBe('$1,500,000.00 of $3,000,000.00');
    expect(conditionText({ value: 0, needed: 0, unit: 'label', text: 'none known' })).toBe(
      'none known',
    );
  });

  it('colours each band', () => {
    expect(['low', 'raised', 'high', 'severe'].map(riskColour)).toEqual([
      'teal',
      'yellow',
      'orange',
      'red',
    ]);
  });
});
