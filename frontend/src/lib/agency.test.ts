import { describe, expect, it } from 'vitest';
import {
  GENERATED_LABEL,
  kindLabel,
  outcomeLabel,
  shockMark,
  stageLabel,
  stageRank,
  suspicionText,
  termColour,
} from './agency';

describe('agency labels', () => {
  it('orders stages as cases run', () => {
    expect(stageRank('surveillance')).toBeLessThan(stageRank('trial'));
    expect(stageRank('unknown')).toBe(5);
  });

  it('names stages, outcomes and kinds', () => {
    expect(stageLabel('indictment')).toBe('Indictment');
    expect(outcomeLabel(null)).toBe('Open');
    expect(outcomeLabel('plea')).toBe('Plea');
    expect(kindLabel('site')).toBe('Site');
  });

  it('colours term bands and writes a suspicion range', () => {
    expect(termColour('high')).toBe('red');
    expect(termColour('none')).toBe('gray');
    expect(suspicionText('slight', 'strong')).toBe('slight to strong');
  });
});

describe('generated entries (PL-M13)', () => {
  it('marks a generated shock and leaves dated history unmarked', () => {
    expect(shockMark({ generated: true })).toBe(GENERATED_LABEL);
    expect(shockMark({ generated: false })).toBeNull();
    expect(shockMark({})).toBeNull();
  });
});
