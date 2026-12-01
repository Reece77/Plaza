// The in-game screens: the left navigation, the 1-9 hotkeys and the command palette all read
// this list (TST's nav.ts pattern). Each milestone adds its own; PL-M1a adds People.

export interface Screen {
  label: string;
  path: string; // under /game/<save>/; '' is the Overview
}

export const SCREENS: readonly Screen[] = [
  { label: 'Overview', path: '' },
  { label: 'People', path: 'people' },
  { label: 'Territory map', path: 'territory' }, // PL-M0b
];
