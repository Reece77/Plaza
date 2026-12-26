import { describe, expect, it } from 'vitest';
import { endColour, matches, moodColour, targetKey, toggleMove } from './sitdowns';

describe('sit-downs', () => {
  it('keeps at most the moves a round allows, dropping the oldest', () => {
    expect(toggleMove([], 'respect', 2)).toEqual(['respect']);
    expect(toggleMove(['respect'], 'respect', 2)).toEqual([]);
    expect(toggleMove(['respect', 'press'], 'reason', 2)).toEqual(['press', 'reason']);
  });

  it('colours a mood and an end', () => {
    expect([moodColour('At ease'), moodColour('Losing patience')]).toEqual(['teal', 'orange']);
    expect([endColour('agreed'), endColour('walked'), endColour('closed')]).toEqual([
      'teal',
      'red',
      'gray',
    ]);
  });

  it('narrows the list to what a link asked for', () => {
    const toll = { about: 'toll', subject_id: 3, member_id: 0 };
    expect([matches(toll, null), matches(toll, 'toll'), matches(toll, 'truce')]).toEqual([
      true,
      true,
      false,
    ]);
    expect(targetKey(toll)).toBe('toll-3-0');
  });
});
