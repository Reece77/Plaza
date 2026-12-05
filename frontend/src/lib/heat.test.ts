import { describe, expect, it } from 'vitest';
import { BANDS, bandColour, bandFill, bandLabel, bandRank, trendLabel } from './heat';

describe('heat formatting', () => {
  it('orders the five bands from low to extreme', () => {
    expect(BANDS.map(bandRank)).toEqual([0, 1, 2, 3, 4]);
    expect(bandRank(null)).toBe(-1);
  });

  it('names and colours a band', () => {
    expect(bandLabel('severe')).toBe('Severe');
    expect(bandLabel(null)).toBe('None');
    expect(bandColour('extreme')).toBe('grape');
    expect(bandColour('unknown')).toBe('gray');
    expect(new Set(BANDS.map(bandFill)).size).toBe(5);
  });

  it('words a trend', () => {
    expect(trendLabel('rising')).toBe('↑ rising');
    expect(trendLabel(null)).toBe('');
  });
});
