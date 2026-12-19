import { describe, expect, it } from 'vitest';
import {
  RELATIONSHIP_LABELS,
  relationshipColour,
  relationshipRole,
  relationshipText,
} from './relationships';

describe('relationship labels', () => {
  it('words a label', () => {
    expect(relationshipText('strained')).toBe('Strained');
    expect(relationshipText('')).toBe('');
    expect(relationshipRole('the leader')).toBe('The leader');
  });

  it('colours each of the five labels apart, and an unknown one grey', () => {
    expect(new Set(RELATIONSHIP_LABELS.map(relationshipColour)).size).toBe(5);
    expect(relationshipColour('unknown')).toBe('gray');
  });
});
