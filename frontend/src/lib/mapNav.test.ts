import { describe, expect, it } from 'vitest';
import { labelSides, moveSelection, nearestInDirection, placePoints, type Placed } from './mapNav';

// A plus shape around a centre, and one point far off to the side.
const PLUS: Placed[] = [
  { id: 1, x: 50, y: 50 },
  { id: 2, x: 50, y: 10 }, // up
  { id: 3, x: 50, y: 90 }, // down
  { id: 4, x: 10, y: 50 }, // left
  { id: 5, x: 90, y: 50 }, // right
  { id: 6, x: 95, y: 5 }, // up and right, nearer the right
];

describe('nearestInDirection', () => {
  it('moves along each arrow', () => {
    expect(nearestInDirection(PLUS, 1, 'up')).toBe(2);
    expect(nearestInDirection(PLUS, 1, 'down')).toBe(3);
    expect(nearestInDirection(PLUS, 1, 'left')).toBe(4);
    expect(nearestInDirection(PLUS, 1, 'right')).toBe(5);
  });

  it('stays put when nothing lies that way', () => {
    expect(nearestInDirection(PLUS, 4, 'left')).toBe(4);
    expect(nearestInDirection(PLUS, 99, 'up')).toBe(99);
  });

  it('prefers the point most nearly in line', () => {
    expect(nearestInDirection(PLUS, 5, 'up')).toBe(6);
    expect(nearestInDirection(PLUS, 2, 'right')).toBe(6);
  });

  it('can reach every point from any other by arrows alone', () => {
    const keys = ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'];
    for (const start of PLUS) {
      const seen = new Set([start.id]);
      const todo = [start.id];
      while (todo.length) {
        const at = todo.pop() ?? start.id;
        for (const key of keys) {
          const next = moveSelection(PLUS, at, key) ?? at;
          if (!seen.has(next)) {
            seen.add(next);
            todo.push(next);
          }
        }
      }
      expect(seen.size).toBe(PLUS.length);
    }
  });
});

describe('moveSelection', () => {
  it('Home and End go to the first and last plaza by id', () => {
    expect(moveSelection(PLUS, 3, 'Home')).toBe(1);
    expect(moveSelection(PLUS, 3, 'End')).toBe(6);
  });

  it('ignores other keys', () => {
    expect(moveSelection(PLUS, 3, 'Enter')).toBeNull();
  });
});

describe('placePoints', () => {
  it('puts north up and fits the box', () => {
    const placed = placePoints(
      [
        { id: 1, lat: 30, lon: -110 },
        { id: 2, lat: 25, lon: -105 },
      ],
      200,
      100,
      10,
    );
    const [north, south] = placed;
    expect(north.y).toBeLessThan(south.y);
    expect(north.x).toBeLessThan(south.x);
    for (const p of placed) {
      expect(p.x).toBeGreaterThanOrEqual(10);
      expect(p.x).toBeLessThanOrEqual(190);
      expect(p.y).toBeGreaterThanOrEqual(10);
      expect(p.y).toBeLessThanOrEqual(90);
    }
  });

  it('handles an empty map', () => {
    expect(placePoints([], 100, 100, 10)).toEqual([]);
  });
});

describe('labelSides', () => {
  it('moves a label left when a marker crowds its right or the edge is near', () => {
    const sides = labelSides(
      [
        { id: 1, x: 100, y: 50, labelWidth: 60 }, // marker 2 sits in its right-hand label
        { id: 2, x: 130, y: 52, labelWidth: 60 },
        { id: 3, x: 60, y: 200, labelWidth: 60 },
        { id: 4, x: 390, y: 300, labelWidth: 60 }, // the right edge is near
      ],
      400,
    );
    expect(sides.get(1)).toBe('end');
    expect(sides.get(2)).toBe('start');
    expect(sides.get(3)).toBe('start');
    expect(sides.get(4)).toBe('end');
  });

  it('avoids a label placed earlier', () => {
    const sides = labelSides(
      [
        { id: 1, x: 100, y: 50, labelWidth: 100 }, // its left would clip
        { id: 2, x: 90, y: 62, labelWidth: 50 }, // its right would cross label 1
      ],
      400,
    );
    expect(sides.get(1)).toBe('start');
    expect(sides.get(2)).toBe('end');
  });
});
