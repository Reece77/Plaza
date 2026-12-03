import { describe, expect, it } from 'vitest';
import { layoutGraph, moveInGraph, neighboursOf, type GraphIn } from './supplyGraph';

const GRAPH: GraphIn = {
  products: [
    { key: 'a', name: 'A' },
    { key: 'b', name: 'B' },
  ],
  families: [
    { key: 'fa', name: 'FA' },
    { key: 'fb', name: 'FB' },
  ],
  nodes: [
    { key: 'cat', name: 'Cat', node_kind: 'category' },
    { key: 'p1', name: 'P1', node_kind: 'precursor' },
  ],
  edges: [
    { source: 'a', target: 'cat', kind: 'requires' },
    { source: 'fa', target: 'a', kind: 'requires' },
    { source: 'fb', target: 'b', kind: 'requires' },
    { source: 'fb', target: 'p1', kind: 'accepts' },
    { source: 'fb', target: 'missing', kind: 'accepts' },
  ],
};

describe('layoutGraph', () => {
  const { nodes, edges } = layoutGraph(GRAPH);

  it('puts inputs left (precursors first), families in the middle and products right', () => {
    expect(nodes.map((n) => [n.key, n.column, n.row])).toEqual([
      ['p1', 0, 0],
      ['cat', 0, 1],
      ['fa', 1, 0],
      ['fb', 1, 1],
      ['a', 2, 0],
      ['b', 2, 1],
    ]);
  });

  it('draws every edge left to right and drops edges to unknown nodes', () => {
    expect(edges).toEqual([
      { from: 'cat', to: 'a', kind: 'requires' },
      { from: 'fa', to: 'a', kind: 'requires' },
      { from: 'fb', to: 'b', kind: 'requires' },
      { from: 'p1', to: 'fb', kind: 'accepts' },
    ]);
    expect([...neighboursOf(edges, 'fb')].sort()).toEqual(['b', 'p1']);
  });

  it('moves by arrow keys', () => {
    expect(moveInGraph(nodes, 'p1', 'ArrowDown')).toBe('cat');
    expect(moveInGraph(nodes, 'p1', 'ArrowUp')).toBeNull();
    expect(moveInGraph(nodes, 'cat', 'ArrowRight')).toBe('fb');
    expect(moveInGraph(nodes, 'fb', 'ArrowRight')).toBe('b');
    expect(moveInGraph(nodes, 'b', 'ArrowRight')).toBeNull();
    expect(moveInGraph(nodes, 'a', 'ArrowLeft')).toBe('fa');
    expect(moveInGraph(nodes, 'fa', 'End')).toBe('b');
    expect(moveInGraph(nodes, 'b', 'Home')).toBe('p1');
  });
});
