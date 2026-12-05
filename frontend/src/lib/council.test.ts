import { describe, expect, it } from 'vitest';
import {
  confidenceColour,
  confidenceText,
  monthName,
  motionValue,
  pct,
  predictedRange,
  rateChoices,
  trendText,
  voteLabel,
} from './council';

describe('council formatting', () => {
  it('shows basis points as percentages', () => {
    expect(pct(2000)).toBe('20.0%');
    expect(pct(2550)).toBe('25.5%');
  });

  it('words motion values by kind', () => {
    expect(motionValue('tribute', 2500)).toBe('25.0% tribute');
    expect(motionValue('expansion', 1)).toBe('1 claim');
    expect(motionValue('expansion', 3)).toBe('3 claims');
    expect(motionValue('remove_leader', 1)).toBe('remove the leader');
    expect(motionValue('remove_leader', 0)).toBe('keep the leader');
  });

  it('collapses a range with no spread', () => {
    expect(predictedRange(4000, 7000)).toBe('40.0% to 70.0%');
    expect(predictedRange(10000, 10000)).toBe('100.0%');
  });

  it('words vote codes', () => {
    expect(voteLabel(1)).toBe('Yes');
    expect(voteLabel(0)).toBe('No');
    expect(voteLabel(-1)).toBe('');
  });

  it('colours confidence against the low line', () => {
    expect(confidenceColour(25, 30)).toBe('red');
    expect(confidenceColour(40, 30)).toBeUndefined();
    expect(confidenceColour(60, 30)).toBeUndefined();
    expect(confidenceColour(null, 30)).toBeUndefined();
  });

  it('rounds confidence and signs the trend', () => {
    expect(confidenceText(59.6)).toBe('60');
    expect(confidenceText(null)).toBe('—');
    expect(trendText(1.24)).toBe('+1.2');
    expect(trendText(-0.5)).toBe('−0.5');
    expect(trendText(0.01)).toBe('0.0');
  });

  it('lists the tribute rule choices on its grid', () => {
    expect(rateChoices(500, 2000, 500)).toEqual([500, 1000, 1500, 2000]);
    expect(rateChoices(500, 2000, 0)).toEqual([]);
  });

  it('names months', () => {
    expect(monthName(12)).toBe('December');
    expect(monthName(11)).toBe('November');
  });
});
