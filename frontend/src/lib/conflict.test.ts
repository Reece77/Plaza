import { describe, expect, it } from 'vitest';
import {
  endLabel,
  explainValue,
  hundredths,
  intensityLabel,
  shiftLabel,
  warStatus,
} from './conflict';

describe('conflict labels', () => {
  it('names intensities and ends in the ADR words', () => {
    expect(intensityLabel('all_out')).toBe('All-out');
    expect(intensityLabel('open_conflict')).toBe('Open conflict');
    expect(endLabel('agency')).toBe("The agency's pressure");
    expect(warStatus('active', '')).toBe('Active');
    expect(warStatus('ended', 'truce')).toBe('Ended: Truce');
  });

  it('formats hundredths and signed shifts', () => {
    expect(hundredths(431)).toBe('4.31');
    expect(shiftLabel(340)).toBe('+3.4');
    expect(shiftLabel(-46)).toBe('-0.5');
    expect(shiftLabel(0)).toBe('0.0');
  });

  it('formats explain values by unit', () => {
    const money = (c: number) => `M${c / 100}`;
    expect(explainValue(250, 'strength', money)).toBe('2.50');
    expect(explainValue(-120, 'bp', money)).toBe('-1.2');
    expect(explainValue(5000, 'cents', money)).toBe('M50');
    expect(explainValue(3, 'count', money)).toBe('3');
  });
});
