// PL-M10c: colleague relationships are shown only as labels (the value is a hidden true value).
// Formatting only: the label comes from the API.

export const RELATIONSHIP_LABELS = ['hostile', 'strained', 'neutral', 'good', 'close'] as const;
export type RelationshipLabel = (typeof RELATIONSHIP_LABELS)[number];

const COLOURS: Readonly<Record<RelationshipLabel, string>> = {
  hostile: 'red',
  strained: 'orange',
  neutral: 'gray',
  good: 'teal',
  close: 'green',
};

/** "Strained", "Good" ... for a label; the label itself when unknown. */
export function relationshipText(label: string): string {
  return label ? label.charAt(0).toUpperCase() + label.slice(1) : '';
}

export function relationshipColour(label: string): string {
  return COLOURS[label as RelationshipLabel] ?? 'gray';
}

/** "Unit leader" or "The leader", for the row's heading. */
export function relationshipRole(role: string): string {
  return relationshipText(role);
}
