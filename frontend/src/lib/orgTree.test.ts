import { describe, expect, it } from 'vitest';
import { layoutTree, percent } from './orgTree';

describe('layoutTree', () => {
  it('puts the leader alone at the top', () => {
    expect(layoutTree([])).toEqual([{ id: null, depth: 0, x: 0 }]);
  });

  it('centres parents over their children', () => {
    const placed = layoutTree([
      { id: 1, parent_id: null },
      { id: 2, parent_id: 1 },
      { id: 3, parent_id: 1 },
      { id: 4, parent_id: null },
    ]);
    const at = new Map(placed.map((p) => [p.id, p]));
    expect(at.get(2)).toEqual({ id: 2, depth: 2, x: 0 });
    expect(at.get(3)).toEqual({ id: 3, depth: 2, x: 1 });
    expect(at.get(1)).toEqual({ id: 1, depth: 1, x: 0.5 });
    expect(at.get(4)).toEqual({ id: 4, depth: 1, x: 2 });
    expect(at.get(null)).toEqual({ id: null, depth: 0, x: 1.25 });
  });
});

describe('percent', () => {
  it('shows basis points as whole percent', () => {
    expect(percent(4000)).toBe('40%');
    expect(percent(9750)).toBe('98%');
  });
});
