// PL-M19: the legitimacy screens' formatting (ADR PL-0018). Every value, share and band comes from
// the API; this file only turns them into words and colours, and computes nothing.
import { formatMoney } from '../core/lib/format';

/** A value in its unit. A 'label' value carries its words in `text`. */
export function legitimacyValue(value: number, unit: string, text = ''): string {
  switch (unit) {
    case 'cents':
      return formatMoney(value);
    case 'months':
      return value === 1 ? '1 month' : `${value} months`;
    case 'pct':
      return `${value}%`;
    case 'label':
      return text;
    default:
      return String(value);
  }
}

/** A condition's standing: "value of needed", or its word. */
export function conditionText(c: {
  value: number;
  needed: number;
  unit: string;
  text: string;
}): string {
  if (c.unit === 'label') return c.text;
  return `${legitimacyValue(c.value, c.unit)} of ${legitimacyValue(c.needed, c.unit)}`;
}

/** A scrutiny or tracing band's colour. */
export function riskColour(band: string): string {
  switch (band) {
    case 'severe':
      return 'red';
    case 'high':
      return 'orange';
    case 'raised':
      return 'yellow';
    default:
      return 'teal';
  }
}
