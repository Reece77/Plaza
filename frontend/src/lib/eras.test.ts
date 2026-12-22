// PL-M12: the era and race labels.
import { describe, expect, it } from 'vitest';
import { controlEffect, firstLine } from './eras';

const control = {
  title: 'A control',
  kind: 'listing' as const,
  announced_label: 'Mar 2017',
  lands_label: 'Oct 2017',
  in_force: true,
  generated: false,
  cost_bp: 5000,
  risk_bp: 3000,
  tracking: 1,
};
const row = {
  family: 'f',
  name: 'F',
  node: 'family_f',
  state: 'open' as const,
  reason: '',
  opens_label: 'Oct 2019',
  first: null,
  lead_months: 0,
};

describe('controlEffect', () => {
  it('lists what a control adds', () => {
    expect(controlEffect(control)).toBe(
      'Listing: cost +50%, scheduling risk +30 points, tracking +1',
    );
    expect(controlEffect({ ...control, kind: 'tightening', tracking: 0 })).toBe(
      'Tightening: cost +50%, scheduling risk +30 points',
    );
  });
  it('says when a control is already in the base values', () => {
    expect(controlEffect({ ...control, kind: 'shown', cost_bp: 0, risk_bp: 0, tracking: 0 })).toBe(
      'Already in the base values',
    );
  });
});

describe('firstLine', () => {
  it('names the first through, or nobody', () => {
    expect(firstLine(row)).toBe('');
    const first = { name: 'Los Otros', you: false, date_label: 'Dec 2017' };
    expect(firstLine({ ...row, first })).toBe('; first through: Los Otros, Dec 2017');
    expect(firstLine({ ...row, first: { ...first, you: true }, lead_months: 5 })).toBe(
      '; first through: you, Dec 2017 (5 months of lead left)',
    );
  });
});
