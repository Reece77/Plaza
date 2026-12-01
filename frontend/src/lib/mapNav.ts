// The territory map's drawing and keyboard navigation (PL-M0b). Presentation only: positions
// come from the API's latitude and longitude, and no game value is computed here.

export interface MapPoint {
  id: number;
  lat: number;
  lon: number;
}

export interface Placed {
  id: number;
  x: number;
  y: number;
}

export type Direction = 'up' | 'down' | 'left' | 'right';

export const ARROW_KEYS: Readonly<Record<string, Direction>> = {
  ArrowUp: 'up',
  ArrowDown: 'down',
  ArrowLeft: 'left',
  ArrowRight: 'right',
};

/** Fit the points into a width x height box with a margin, north up (an equirectangular
 *  projection, with longitude scaled by the cosine of the mean latitude). */
export function placePoints(
  points: readonly MapPoint[],
  width: number,
  height: number,
  margin: number,
): Placed[] {
  if (points.length === 0) return [];
  const meanLat = points.reduce((s, p) => s + p.lat, 0) / points.length;
  const kx = Math.cos((meanLat * Math.PI) / 180);
  const xs = points.map((p) => p.lon * kx);
  const ys = points.map((p) => p.lat);
  const [minX, maxX, minY, maxY] = [
    Math.min(...xs),
    Math.max(...xs),
    Math.min(...ys),
    Math.max(...ys),
  ];
  const spanX = Math.max(maxX - minX, 1e-9);
  const spanY = Math.max(maxY - minY, 1e-9);
  const scale = Math.min((width - 2 * margin) / spanX, (height - 2 * margin) / spanY);
  const offX = (width - scale * spanX) / 2;
  const offY = (height - scale * spanY) / 2;
  return points.map((p, i) => ({
    id: p.id,
    x: offX + (xs[i] - minX) * scale,
    y: offY + (maxY - ys[i]) * scale,
  }));
}

const UNIT: Readonly<Record<Direction, [number, number]>> = {
  up: [0, -1],
  down: [0, 1],
  left: [-1, 0],
  right: [1, 0],
};

/** The nearest point in a direction (screen coordinates), within 60 degrees either side of it;
 *  `from` itself when there is none. Sideways distance counts double, so the point most nearly
 *  in line wins over a slightly closer one off to the side. */
export function nearestInDirection(
  points: readonly Placed[],
  from: number,
  dir: Direction,
): number {
  const origin = points.find((p) => p.id === from);
  if (!origin) return from;
  const [ux, uy] = UNIT[dir];
  let best = from;
  let bestScore = Infinity;
  for (const p of points) {
    if (p.id === from) continue;
    const dx = p.x - origin.x;
    const dy = p.y - origin.y;
    const along = dx * ux + dy * uy;
    const side = Math.abs(dx * uy - dy * ux);
    if (along <= 0 || side > along * Math.sqrt(3)) continue;
    const score = along + 2 * side;
    if (score < bestScore || (score === bestScore && p.id < best)) {
      bestScore = score;
      best = p.id;
    }
  }
  return best;
}

/** The plaza a key moves the selection to: arrows by direction, Home and End to the first
 *  and last plaza by id; null for any other key. */
export function moveSelection(points: readonly Placed[], from: number, key: string): number | null {
  const dir = ARROW_KEYS[key];
  if (dir) return nearestInDirection(points, from, dir);
  const ids = points.map((p) => p.id).sort((a, b) => a - b);
  if (key === 'Home') return ids[0] ?? null;
  if (key === 'End') return ids[ids.length - 1] ?? null;
  return null;
}

export interface Labelled extends Placed {
  labelWidth: number; // the label's estimated width in pixels
}

const GAP = 10; // pixels between a marker and its label
const HALF_LINE = 7; // pixels above and below a label's baseline that it occupies

/** Which side of its marker each label goes, 'start' (right) or 'end' (left), chosen greedily
 *  in id order so a label clips the box and overlaps earlier labels and other markers as
 *  little as it can; right wins a tie. */
export function labelSides(
  points: readonly Labelled[],
  width: number,
): Map<number, 'start' | 'end'> {
  type Box = [number, number, number, number]; // left, right, top, bottom
  const taken: Box[] = [];
  const overlaps = (a: Box, b: Box) => a[0] < b[1] && b[0] < a[1] && a[2] < b[3] && b[2] < a[3];
  const sides = new Map<number, 'start' | 'end'>();
  for (const p of [...points].sort((a, b) => a.id - b.id)) {
    const boxes: Record<'start' | 'end', Box> = {
      start: [p.x + GAP, p.x + GAP + p.labelWidth, p.y - HALF_LINE, p.y + HALF_LINE],
      end: [p.x - GAP - p.labelWidth, p.x - GAP, p.y - HALF_LINE, p.y + HALF_LINE],
    };
    const cost = (box: Box) =>
      (box[0] < 0 || box[1] > width ? 100 : 0) +
      10 * taken.filter((t) => overlaps(t, box)).length +
      points.filter((q) => q.id !== p.id && overlaps([q.x - 6, q.x + 6, q.y - 6, q.y + 6], box))
        .length;
    const side = cost(boxes.end) < cost(boxes.start) ? 'end' : 'start';
    sides.set(p.id, side);
    taken.push(boxes[side]);
  }
  return sides;
}
