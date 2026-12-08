import { describe, expect, it } from 'vitest';
import { actionLabel, sizeRank, strengthLabel, strengthRank } from './rivals';

describe('rivals labels', () => {
  it('labels a strength range and a single band', () => {
    expect(strengthLabel('fair', 'dominant')).toBe('Fair to dominant');
    expect(strengthLabel('weak', 'weak')).toBe('Weak');
  });
  it('sorts strength by its low band, then its high', () => {
    expect(strengthRank('weak', 'strong')).toBeLessThan(strengthRank('fair', 'fair'));
    expect(strengthRank('fair', 'strong')).toBeLessThan(strengthRank('fair', 'dominant'));
  });
  it('sorts size bands and labels moves', () => {
    expect(sizeRank('crew')).toBeLessThan(sizeRank('network'));
    expect(actionLabel('go_quiet')).toBe('Going quiet');
    expect(actionLabel('something_new')).toBe('Something new');
  });
});
