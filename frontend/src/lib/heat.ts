// PL-M5a: heat's formatting (spec 17; ADR PL-0005). Heat is shown only as bands, trends and
// shares in 5% steps; the API never sends a value, and this file computes none.

export const BANDS = ['low', 'raised', 'high', 'severe', 'extreme'] as const;
export type Band = (typeof BANDS)[number];

const COLOURS: Readonly<Record<Band, string>> = {
  low: 'gray',
  raised: 'yellow',
  high: 'orange',
  severe: 'red',
  extreme: 'grape',
};

/** A band's position for sorting (low first); an unknown band sorts first. */
export function bandRank(band: string | null | undefined): number {
  return band ? Math.max(0, BANDS.indexOf(band as Band)) : -1;
}

export function bandColour(band: string | null | undefined): string {
  return band && band in COLOURS ? COLOURS[band as Band] : 'gray';
}

export function bandLabel(band: string | null | undefined): string {
  if (!band) return 'None';
  return band.charAt(0).toUpperCase() + band.slice(1);
}

const TREND_TEXT: Readonly<Record<string, string>> = {
  rising: '↑ rising',
  steady: '→ steady',
  falling: '↓ falling',
};

export function trendLabel(trend: string | null | undefined): string {
  return trend ? (TREND_TEXT[trend] ?? trend) : '';
}

/** The map's heat view shades a plaza by its band. */
export function bandFill(band: string | null | undefined): string {
  switch (band) {
    case 'raised':
      return '#8a7a1f';
    case 'high':
      return '#a0561c';
    case 'severe':
      return '#9b2c2c';
    case 'extreme':
      return '#6b2c8a';
    case 'low':
      return '#3a4a3f';
    default:
      return '#2a2f36';
  }
}
