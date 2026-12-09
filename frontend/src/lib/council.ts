// PL-M6: formatting for the Council screen. No game logic: every value comes from the API; these
// helpers only turn basis points, weights and vote codes into words.

export type MotionKind = 'tribute' | 'expansion' | 'remove_leader' | 'break_alliance'; // PL-M7b

/** A basis-point share as a percentage with one decimal, e.g. 2000 -> "20.0%". */
export const pct = (bp: number) => `${(bp / 100).toFixed(1)}%`;

/** A motion's proposal or standing value in words. */
export function motionValue(kind: MotionKind, value: number): string {
  if (kind === 'tribute') return `${pct(value)} tribute`;
  if (kind === 'expansion') return `${value} ${value === 1 ? 'claim' : 'claims'}`;
  if (kind === 'break_alliance') return 'break the alliance'; // PL-M7b
  return value === 1 ? 'remove the leader' : 'keep the leader';
}

export const MOTION_TITLE: Readonly<Record<MotionKind, string>> = {
  tribute: 'Tribute rule',
  expansion: 'Expansion mandate',
  remove_leader: 'Challenge to the leader',
  break_alliance: 'Breaking an alliance', // PL-M7b
};

/** The predicted range of yes weight, as shares of the council's weight. */
export function predictedRange(lowBp: number, highBp: number): string {
  return lowBp === highBp ? pct(lowBp) : `${pct(lowBp)} to ${pct(highBp)}`;
}

/** A seat's vote code (1 yes, 0 no, -1 not given) in words. */
export function voteLabel(vote: number): string {
  if (vote === 1) return 'Yes';
  if (vote === 0) return 'No';
  return '';
}

/** The colour a confidence shows in: red under the API's low line. */
export function confidenceColour(confidence: number | null, lowLine: number): string | undefined {
  if (confidence === null) return undefined;
  return confidence < lowLine ? 'red' : undefined;
}

/** Confidence shown as a whole number, as attributes are. */
export const confidenceText = (confidence: number | null) =>
  confidence === null ? '—' : String(Math.round(confidence));

/** A month's movement, signed, one decimal. */
export function trendText(trend: number): string {
  if (Math.abs(trend) < 0.05) return '0.0';
  return `${trend > 0 ? '+' : '−'}${Math.abs(trend).toFixed(1)}`;
}

/** The tribute rule's choices from the API's bounds and step, in basis points. */
export function rateChoices(minBp: number, maxBp: number, stepBp: number): number[] {
  const out: number[] = [];
  if (stepBp <= 0) return out;
  for (let bp = minBp; bp <= maxBp; bp += stepBp) out.push(bp);
  return out;
}

const MONTHS = [
  'January',
  'February',
  'March',
  'April',
  'May',
  'June',
  'July',
  'August',
  'September',
  'October',
  'November',
  'December',
];

/** A month number (1-12) as its name. */
export const monthName = (month: number) => MONTHS[month - 1] ?? String(month);
