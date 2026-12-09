// PL-M3b: the Supply chain screen's layout. The requires-graph in three columns: inputs
// (precursors, then reagent categories) on the left, process families in the middle, products
// on the right. Edges are the API's: a family `accepts` a precursor, a family `requires` its
// product, a product `requires` a reagent category. Layout only: no game value is computed.
// PL-M7c: a plant input sits with the precursors (a family accepts it); an imported product
// (the API's `supply: 'imported'`) gets an "Imports" node in the families column, keyed
// `import:<product>`, joined to it by a requires edge.

export interface GraphNodeIn {
  key: string;
  name: string;
}

export type InputKind = 'precursor' | 'plant_input' | 'category';

export interface GraphIn {
  products: readonly (GraphNodeIn & { supply?: string })[];
  families: readonly GraphNodeIn[];
  nodes: readonly (GraphNodeIn & { node_kind: InputKind })[];
  edges: readonly { source: string; target: string; kind: 'requires' | 'accepts' }[];
}

export type Column = 0 | 1 | 2;

export interface PlacedNode {
  key: string;
  name: string;
  kind: InputKind | 'family' | 'import' | 'product';
  column: Column;
  row: number;
  x: number;
  y: number;
}

export interface PlacedEdge {
  from: string; // the left-hand node
  to: string; // the right-hand node
  kind: 'requires' | 'accepts';
}

export const COLUMN_X: readonly number[] = [20, 260, 500];
export const ROW_PX = 34;
export const IMPORT_PREFIX = 'import:';
export const TOP_PX = 30;

export function layoutGraph(g: GraphIn): { nodes: PlacedNode[]; edges: PlacedEdge[] } {
  const inputs = [
    ...g.nodes.filter((n) => n.node_kind === 'precursor'),
    ...g.nodes.filter((n) => n.node_kind === 'plant_input'),
    ...g.nodes.filter((n) => n.node_kind === 'category'),
  ];
  const imported = g.products.filter((p) => p.supply === 'imported');
  const middle = [
    ...g.families.map((n) => ({ ...n, kind: 'family' as const })),
    ...imported.map((p) => ({
      key: `${IMPORT_PREFIX}${p.key}`,
      name: `Imports: ${p.name}`,
      kind: 'import' as const,
    })),
  ];
  const columns: [readonly (GraphNodeIn & { kind: PlacedNode['kind'] })[], Column][] = [
    [inputs.map((n) => ({ ...n, kind: n.node_kind })), 0],
    [middle, 1],
    [g.products.map((n) => ({ ...n, kind: 'product' as const })), 2],
  ];
  const nodes: PlacedNode[] = [];
  for (const [list, column] of columns) {
    list.forEach((n, row) =>
      nodes.push({
        key: n.key,
        name: n.name,
        kind: n.kind,
        column,
        row,
        x: COLUMN_X[column],
        y: TOP_PX + row * ROW_PX,
      }),
    );
  }
  const at = new Map(nodes.map((n) => [n.key, n]));
  const edges: PlacedEdge[] = [];
  const links = [
    ...g.edges,
    ...imported.map((p) => ({
      source: `${IMPORT_PREFIX}${p.key}`,
      target: p.key,
      kind: 'requires' as const,
    })),
  ];
  for (const e of links) {
    const a = at.get(e.source);
    const b = at.get(e.target);
    if (!a || !b) continue;
    const [from, to] = a.column <= b.column ? [a, b] : [b, a];
    edges.push({ from: from.key, to: to.key, kind: e.kind });
  }
  return { nodes, edges };
}

/** The keys joined to `key` by an edge, in either direction. */
export function neighboursOf(edges: readonly PlacedEdge[], key: string): Set<string> {
  const out = new Set<string>();
  for (const e of edges) {
    if (e.from === key) out.add(e.to);
    if (e.to === key) out.add(e.from);
  }
  return out;
}

/** Arrow-key movement: up and down within a column, left and right to the nearest row of the
 * next non-empty column; Home and End to the first and last node. Null when nothing moves. */
export function moveInGraph(
  nodes: readonly PlacedNode[],
  key: string,
  arrow: string,
): string | null {
  const here = nodes.find((n) => n.key === key);
  if (!here || nodes.length === 0) return null;
  if (arrow === 'Home') return nodes[0].key;
  if (arrow === 'End') return nodes[nodes.length - 1].key;
  const column = (c: number) => nodes.filter((n) => n.column === c);
  if (arrow === 'ArrowUp' || arrow === 'ArrowDown') {
    const list = column(here.column);
    const next = list[here.row + (arrow === 'ArrowUp' ? -1 : 1)];
    return next ? next.key : null;
  }
  if (arrow === 'ArrowLeft' || arrow === 'ArrowRight') {
    const step = arrow === 'ArrowLeft' ? -1 : 1;
    for (let c = here.column + step; c >= 0 && c <= 2; c += step) {
      const list = column(c);
      if (list.length > 0) return list[Math.min(here.row, list.length - 1)].key;
    }
  }
  return null;
}
