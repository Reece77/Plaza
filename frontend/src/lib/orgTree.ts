// Layout of the Organisation screen's cell diagram (PL-M2): the leader at the top and each
// unit under its parent. Presentation only: the structure itself comes from the API.

export interface TreeUnit {
  id: number;
  parent_id: number | null;
}

export interface Placed {
  id: number | null; // null: the leader's box
  depth: number;
  x: number; // column of the box's centre, in box widths from the left
}

/** Boxes in layers: the root (null) at depth 0; leaves take one column each, left to right in
 * id order; a parent sits centred over its children. */
export function layoutTree(units: readonly TreeUnit[]): Placed[] {
  const children = new Map<number | null, number[]>();
  const known = new Set(units.map((u) => u.id));
  for (const u of [...units].sort((a, b) => a.id - b.id)) {
    const parent = u.parent_id !== null && known.has(u.parent_id) ? u.parent_id : null;
    children.set(parent, [...(children.get(parent) ?? []), u.id]);
  }
  const out: Placed[] = [];
  let next = 0;
  const place = (id: number | null, depth: number): number => {
    const kids = children.get(id) ?? [];
    let x: number;
    if (kids.length === 0) {
      x = next;
      next += 1;
    } else {
      const xs = kids.map((k) => place(k, depth + 1));
      x = (xs[0] + xs[xs.length - 1]) / 2;
    }
    out.push({ id, depth, x });
    return x;
  };
  place(null, 0);
  return out;
}

/** Basis points as a whole percent ("40%"). */
export function percent(bp: number): string {
  return `${Math.round(bp / 100)}%`;
}
