// PL-M15: the Sit-downs screen's small helpers (ADR PL-0023). Every word, step and mood comes from
// the API; this file only keeps the player's picks legal and chooses colours.

/** Toggles a move in the round being prepared, keeping at most `limit` (the oldest pick goes). */
export function toggleMove(picked: readonly string[], move: string, limit: number): string[] {
  if (picked.includes(move)) return picked.filter((m) => m !== move);
  return [...picked, move].slice(-limit);
}

export function moodColour(mood: string): string {
  switch (mood) {
    case 'At ease':
      return 'teal';
    case 'Less patient':
      return 'yellow';
    default:
      return 'orange';
  }
}

export function endColour(end: string): string {
  switch (end) {
    case 'agreed':
      return 'teal';
    case 'walked':
      return 'red';
    default:
      return 'gray';
  }
}

export interface SitdownTarget {
  about: string;
  subject_id: number;
  member_id: number;
}

/** What a link from another screen asked to have shown first (`?about=toll`). */
export function matches(c: SitdownTarget, about: string | null): boolean {
  return about === null || c.about === about;
}

export const targetKey = (c: SitdownTarget) => `${c.about}-${c.subject_id}-${c.member_id}`;
