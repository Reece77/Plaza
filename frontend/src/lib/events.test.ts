import { describe, expect, it } from 'vitest';
import type { GameEventItem } from './api';
import { answeredLine, inboxLabel, keyChoice, SEVERITY_COLOUR } from './events';

const EVENT: GameEventItem = {
  id: 7,
  turn: 18,
  date_label: 'Jul 2007',
  category: 'operations',
  severity: 'minor',
  status: 'open',
  title: 'A supplier delivered short',
  body: 'The sites will run below plan.',
  choices: [
    { key: 'A', label: 'Wait', effects: ['Do nothing: no effect'], do_nothing: true },
    { key: 'B', label: 'Pay a premium', effects: ['−$603 dirty cash'], do_nothing: false },
  ],
  chosen: null,
  chosen_label: null,
  storyline_id: null,
  source: 'template',
};

describe('inbox keys and labels', () => {
  it('answers an open event by its keys, either case, and nothing else', () => {
    expect(keyChoice(EVENT, 'a')).toBe('A');
    expect(keyChoice(EVENT, 'B')).toBe('B');
    expect(keyChoice(EVENT, 'c')).toBeNull(); // no third response
    expect(keyChoice(EVENT, 'Enter')).toBeNull();
    expect(keyChoice(undefined, 'a')).toBeNull();
    expect(keyChoice({ ...EVENT, status: 'answered' }, 'a')).toBeNull();
  });
  it('reads an answered and an unanswered event', () => {
    const answered = { ...EVENT, status: 'answered' as const, chosen: 'B', chosen_label: 'Pay' };
    expect(answeredLine(answered)).toBe('Answered: Pay');
    expect(answeredLine({ ...answered, status: 'auto', chosen_label: 'Wait' })).toBe(
      'Left unanswered: Wait',
    );
  });
  it('counts the inbox in the navigation and colours severities', () => {
    expect(inboxLabel('Inbox', 2)).toBe('Inbox (2)');
    expect(inboxLabel('Inbox', 0)).toBe('Inbox');
    expect(SEVERITY_COLOUR.critical).toBe('red');
  });
});
