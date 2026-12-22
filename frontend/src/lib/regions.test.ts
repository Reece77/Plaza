import { describe, expect, it } from 'vitest';
import type { Region } from './api';
import { countryName, regionLabel, shareLabel } from './regions';

const REGION: Region = {
  id: 3,
  key: 'pacific',
  name: 'Pacific corridor',
  kind: 'corridor',
  status: 'unentered',
  entered_label: null,
  plazas: 6,
  held: 0,
  claims: 0,
  holders: [{ org_id: null, name: 'A network', share_low_bp: 3000, share_high_bp: 4000 }],
  estimated: true,
  traffic: 'busy',
  presence: 'usual',
  wars: 0,
};

describe('regions', () => {
  it('shows an exact share plainly and an estimate as one', () => {
    expect(shareLabel(3750, 3750)).toBe('38%');
    expect(shareLabel(3000, 4000)).toBe('about 30–40%');
  });

  it('reads a region out in full', () => {
    expect(regionLabel(REGION)).toBe(
      'Pacific corridor, Not entered, you hold 0 of 6 plazas, largest holder A network, about 30–40%, traffic busy, an estimate',
    );
    expect(regionLabel({ ...REGION, wars: 1, traffic: null, holders: [] })).toBe(
      'Pacific corridor, Not entered, you hold 0 of 6 plazas, 1 war',
    );
  });

  it('names the countries on the map', () => {
    expect(countryName('EC')).toBe('Ecuador');
    expect(countryName('XX')).toBe('XX');
  });
});
