// The in-game screens: the left navigation, the 1-9 hotkeys and the command palette all read
// this list (TST's nav.ts pattern). Each milestone adds its own; PL-M1a adds People, PL-M1b
// Recruitment, PL-M2 Organisation, PL-M3b Supply chain, Sites and Markets, PL-M4 Books, PL-M3c
// Shipments, PL-M6 Council, PL-M5a Heat and PL-M5b Investigations and Agency (the tenth on: no
// number hotkey; the navigation and the command palette reach them); PL-M7a Rivals, World news
// and History; PL-M8 the Inbox; PL-M17 Automation; PL-M16 Influence, after Investigations;
// PL-M18 Leader and Family; PL-M11 Research; PL-M19 Legitimacy;
// PL-M15 Sit-downs.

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
  { label: 'Shipments', path: 'shipments' }, // PL-M3c
  { label: 'Council', path: 'council' }, // PL-M6: appended
  { label: 'Heat', path: 'heat' }, // PL-M5a: appended after Council
  { label: 'Investigations', path: 'investigations' }, // PL-M5b: appended after Heat
  { label: 'Influence', path: 'influence' }, // PL-M16: after Investigations (no hotkey)
  { label: 'Agency', path: 'agency' }, // PL-M5b
  { label: 'Rivals', path: 'rivals' }, // PL-M7a: appended, with World news and History
  { label: 'World news', path: 'news' },
  { label: 'History', path: 'history' },
  { label: 'Inbox', path: 'inbox' }, // PL-M8: appended
  { label: 'Statistics', path: 'statistics' }, // PL-M9d: appended
  { label: 'Automation', path: 'automation' }, // PL-M17: appended
  { label: 'Leader', path: 'leader' }, // PL-M18: appended, with Family
  { label: 'Family', path: 'family' },
  { label: 'Research', path: 'research' }, // PL-M11: appended
  { label: 'Legitimacy', path: 'legitimacy' }, // PL-M19: appended
  { label: 'Sit-downs', path: 'sitdowns' }, // PL-M15: appended
];
