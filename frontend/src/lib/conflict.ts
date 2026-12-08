// PL-M7b: labels and formatting for wars. Every value comes from the API; these only turn
// its words and units into text.

export const INTENSITIES = ['pressure', 'open_conflict', 'all_out'] as const;
export type Intensity = (typeof INTENSITIES)[number];

const INTENSITY_LABEL: Readonly<Record<string, string>> = {
  pressure: 'Pressure',
  open_conflict: 'Open conflict',
  all_out: 'All-out',
};

const END_LABEL: Readonly<Record<string, string>> = {
  truce: 'Truce',
  exhaustion: 'Exhaustion',
  collapse: 'Collapse',
  agency: "The agency's pressure",
  taken: 'Every plaza decided',
  withdrawn: 'Withdrawn',
};

export const intensityLabel = (v: string) => INTENSITY_LABEL[v] ?? v;
export const endLabel = (v: string) => END_LABEL[v] ?? v;

/** A war's status in a word: active, or how it ended. */
export const warStatus = (status: string, reason: string) =>
  status === 'active' ? 'Active' : `Ended: ${endLabel(reason)}`;

/** Strength and factors arrive in hundredths. */
export const hundredths = (v: number) => (v / 100).toFixed(2);

/** A basis-point shift as signed control points ("+3.4", "-0.5"). */
export function shiftLabel(bp: number): string {
  const pts = (bp / 100).toFixed(1);
  return bp > 0 ? `+${pts}` : pts;
}

/** One explain line's value in its unit, for display. */
export function explainValue(value: number, unit: string, money: (c: number) => string): string {
  switch (unit) {
    case 'strength':
    case 'factor':
      return hundredths(value);
    case 'bp':
      return shiftLabel(value);
    case 'cents':
      return money(value);
    case 'months':
      return `${value} mo`;
    default:
      return String(value);
  }
}
