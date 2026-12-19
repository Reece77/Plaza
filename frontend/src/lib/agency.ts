// PL-M5b: labels and colours for the agency's bands and cases' stages. No game logic: every
// band, stage and range comes from the API; this only names and colours them.

export const STAGE_ORDER = [
  'surveillance',
  'investigation',
  'action',
  'indictment',
  'trial',
] as const;

const STAGE_LABEL: Readonly<Record<string, string>> = {
  surveillance: 'Surveillance',
  investigation: 'Investigation',
  action: 'Action',
  indictment: 'Indictment',
  trial: 'Trial',
};

const OUTCOME_LABEL: Readonly<Record<string, string>> = {
  convicted: 'Convicted',
  acquitted: 'Acquitted',
  plea: 'Plea',
  dropped: 'Dropped',
};

const RESPONSE_LABEL: Readonly<Record<string, string>> = {
  retain_counsel: 'Retain counsel',
  plead: 'Plead',
};

const KIND_LABEL: Readonly<Record<string, string>> = {
  organisation: 'The organisation',
  person: 'Member',
  site: 'Site',
  route: 'Route',
  front: 'Front',
};

export function stageLabel(stage: string | null | undefined): string {
  return stage ? (STAGE_LABEL[stage] ?? stage) : '—';
}

/** For sorting: a stage's place in the case's order (unknown stages last). */
export function stageRank(stage: string): number {
  const i = (STAGE_ORDER as readonly string[]).indexOf(stage);
  return i < 0 ? STAGE_ORDER.length : i;
}

export function outcomeLabel(outcome: string | null | undefined): string {
  return outcome ? (OUTCOME_LABEL[outcome] ?? outcome) : 'Open';
}

export function responseLabel(response: string): string {
  return RESPONSE_LABEL[response] ?? response;
}

export function kindLabel(kind: string): string {
  return KIND_LABEL[kind] ?? kind;
}

export function termColour(band: string): string {
  switch (band) {
    case 'high':
      return 'red';
    case 'moderate':
      return 'orange';
    case 'low':
      return 'yellow';
    default:
      return 'gray';
  }
}

export function suspicionText(low: string, high: string): string {
  return low === high ? low : `${low} to ${high}`;
}

// PL-M13 (ADR PL-0019): a generated entry (from 2026) is marked wherever it is shown, so no
// generated event reads as a forecast of real policy.
export const GENERATED_LABEL = 'Generated';
export const GENERATED_HINT = 'Generated for this game from 2026; not a prediction';

export function shockMark(shock: { generated?: boolean }): string | null {
  return shock.generated ? GENERATED_LABEL : null;
}
