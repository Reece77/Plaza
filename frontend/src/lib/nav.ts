// The in-game screens: the left navigation, the 1-9 hotkeys and the command palette all read
// this list (TST's nav.ts pattern). Each milestone adds its own; PL-M1a adds People, PL-M1b
// Recruitment, PL-M2 Organisation, PL-M3b Supply chain, Sites and Markets, PL-M4 Books,
// PL-M6 Council (the tenth: reached from the navigation and the palette, not a 1-9 hotkey).

export interface Screen {
  label: string;
  path: string; // under /game/<save>/; '' is the Overview
}

export const SCREENS: readonly Screen[] = [
  { label: 'Overview', path: '' },
  { label: 'Territory map', path: 'territory' }, // PL-M0b
  { label: 'People', path: 'people' }, // PL-M1a: appended, so earlier screens keep their hotkeys
  { label: 'Recruitment', path: 'recruitment' }, // PL-M1b: appended after People
  { label: 'Organisation', path: 'organisation' }, // PL-M2: appended after People
  { label: 'Supply chain', path: 'supply' }, // PL-M3b: appended, as are Sites and Markets
  { label: 'Sites', path: 'sites' },
  { label: 'Markets', path: 'markets' },
  { label: 'Books', path: 'books' }, // PL-M4: appended, so earlier screens keep their hotkeys
  { label: 'Council', path: 'council' }, // PL-M6: appended
];
