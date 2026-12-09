// PL-M8: the Inbox's words around the API's events (labels and key handling only; no game
// logic: every title, body, choice and effect line comes from the API).
import type { GameEventItem } from './api';

export const SEVERITY_COLOUR = { critical: 'red', major: 'orange', minor: 'gray' } as const;

/** The choice a key press answers (A, B or C, either case), or null. */
export function keyChoice(event: GameEventItem | undefined, key: string): string | null {
  if (!event || event.status !== 'open' || key.length !== 1) return null;
  const upper = key.toUpperCase();
  return event.choices.some((c) => c.key === upper) ? upper : null;
}

/** How an answered event reads: the response taken, or left to the first response. */
export function answeredLine(event: GameEventItem): string {
  const label = event.chosen_label ?? 'no response';
  return event.status === 'auto' ? `Left unanswered: ${label}` : `Answered: ${label}`;
}

/** The navigation label with the count still to answer. */
export function inboxLabel(label: string, unread: number | undefined): string {
  return unread ? `${label} (${unread})` : label;
}
