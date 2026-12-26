// Server-state hooks over the generated client (TST ADR-0009). No game logic here: every
// number comes from the API; the front end only formats it.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, type Schemas } from '../api/client';
import { announce, invalidatePresentation } from './presentation'; // PL-M9d

export type GameState = Schemas['StateOut'];
export type SaveSummary = Schemas['SaveOut'];
export type Meta = Schemas['MetaOut'];
export type NewGameBody = Schemas['NewGameIn'];
export type ExplainData = Schemas['ExplainOut'];
export type LlmSettings = Schemas['LlmSettingsOut'];
export type CashKpi = 'dirty_cash_cents' | 'clean_cash_cents';

export class ApiError extends Error {
  code: string;

  constructor(code: string, message: string) {
    super(message);
    this.code = code;
  }
}

function unwrap<T>(result: { data?: T; error?: unknown }): T {
  if (result.error !== undefined || result.data === undefined) {
    const body = (result.error ?? {}) as { code?: string; message?: string };
    throw new ApiError(body.code ?? 'error', body.message ?? 'The request failed');
  }
  return result.data;
}

export const useMeta = () =>
  useQuery({ queryKey: ['meta'], queryFn: async () => unwrap(await api.GET('/api/meta')) });

export const useSaves = () =>
  useQuery({ queryKey: ['saves'], queryFn: async () => unwrap(await api.GET('/api/saves')) });

export const useGameState = (slug: string) =>
  useQuery({
    queryKey: ['state', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/state', { params: { path: { slug } } })),
  });

export function useNewGame() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: NewGameBody) => unwrap(await api.POST('/api/saves', { body })),
    onSuccess: () => client.invalidateQueries({ queryKey: ['saves'] }),
  });
}

export function useAdvance(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async () =>
      unwrap(await api.POST('/api/saves/{slug}/advance', { params: { path: { slug } } })),
    onSuccess: (state) => {
      client.setQueryData(['state', slug], state);
      announce(state.achievements_earned); // PL-M9d: the toast
      invalidatePresentation(client, slug);
      void client.invalidateQueries({ queryKey: ['explain', slug] });
      void client.invalidateQueries({ queryKey: ['people', slug] });
      void client.invalidateQueries({ queryKey: ['recruitment', slug] });
      void client.invalidateQueries({ queryKey: ['organisation', slug] });
      void client.invalidateQueries({ queryKey: ['seats', slug] });
      void client.invalidateQueries({ queryKey: ['map', slug] }); // PL-M3a
      void client.invalidateQueries({ queryKey: ['world', slug] }); // PL-M14
      void client.invalidateQueries({ queryKey: ['plaza-explain', slug] });
      invalidateSupply(client, slug); // PL-M3b
      invalidateBooks(client, slug); // PL-M4
      invalidateCouncil(client, slug); // PL-M6
      void client.invalidateQueries({ queryKey: ['saves'] });
      for (const key of ['rivals', 'rival', 'news', 'history']) {
        void client.invalidateQueries({ queryKey: [key, slug] }); // PL-M7a
      }
      invalidateEvents(client, slug); // PL-M8
      for (const key of ['wars', 'war', 'war-explain', 'alliances']) {
        void client.invalidateQueries({ queryKey: [key, slug] }); // PL-M7b
      }
      invalidateAutomation(client, slug); // PL-M17
      invalidateInfluence(client, slug); // PL-M16
      invalidateLeader(client, slug); // PL-M18
      for (const key of ['research', 'research-explain']) {
        void client.invalidateQueries({ queryKey: [key, slug] }); // PL-M11
      }
      invalidateLegitimacy(client, slug); // PL-M19
      void client.invalidateQueries({ queryKey: ['sitdowns', slug] }); // PL-M15
    },
  });
}

export const useExplain = (slug: string, kpi: CashKpi, enabled: boolean) =>
  useQuery({
    queryKey: ['explain', slug, kpi],
    enabled,
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/explain/{kpi}', { params: { path: { slug, kpi } } })),
  });

export const useLlmSettings = () =>
  useQuery({
    queryKey: ['llm'],
    queryFn: async () => unwrap(await api.GET('/api/settings/llm')),
  });

export function useSaveLlmSettings() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: Schemas['LlmSettingsIn']) =>
      unwrap(await api.PUT('/api/settings/llm', { body })),
    onSuccess: (settings) => client.setQueryData(['llm'], settings),
  });
}

export type MapData = Schemas['MapOut'];
export type MapPlaza = Schemas['MapPlazaOut'];

/** The territory map: the plazas and edges (PL-M0b) with each plaza's holder and values
 * (PL-M3a), so it is fetched again after every month and action. */
export const useMap = (slug: string) =>
  useQuery({
    queryKey: ['map', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/map', { params: { path: { slug } } })),
  });

// PL-M3a: territory actions (the same immediate-action endpoint) and a plaza's Explain.
export type PlazaExplain = Schemas['PlazaExplainOut'];
export type PlazaExplainKind = 'control' | 'yield';
export type TerritoryActionBody =
  | Schemas['AssignUnitIn']
  | Schemas['ReleasePlazaIn']
  | Schemas['SetPlazaSpendingIn']
  | Schemas['SetTaxLevelIn']
  | Schemas['SetHomePlazaIn'];

export function useTerritoryAction(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: TerritoryActionBody) =>
      unwrap(await api.POST('/api/saves/{slug}/actions', { params: { path: { slug } }, body })),
    onSettled: () => {
      invalidateCouncil(client, slug); // PL-M6: claims, losses and promotions move it
      for (const key of [
        'map',
        'world', // PL-M14
        'plaza-explain',
        'organisation',
        'state',
        'sites',
        ...LOGISTICS_KEYS,
        'wars', // PL-M7b: a unit sent to a rival's plaza opens a war
        'rivals',
      ]) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
    },
  });
}

export const usePlazaExplain = (
  slug: string,
  plazaId: number,
  what: PlazaExplainKind,
  enabled: boolean,
) =>
  useQuery({
    queryKey: ['plaza-explain', slug, plazaId, what],
    enabled,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/plazas/{plaza_id}/explain/{what}', {
          params: { path: { slug, plaza_id: plazaId, what } },
        }),
      ),
  });

// PL-M1a: the members, as the organisation knows them (revealed ranges only).
export type MemberSummary = Schemas['MemberSummaryOut'];
export type MemberDetail = Schemas['MemberDetailOut'];
export type AttrRange = Schemas['AttrRangeOut'];

export const usePeople = (slug: string) =>
  useQuery({
    queryKey: ['people', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/people', { params: { path: { slug } } })),
  });

export const usePerson = (slug: string, personId: number) =>
  useQuery({
    queryKey: ['people', slug, personId],
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/people/{person_id}', {
          params: { path: { slug, person_id: personId } },
        }),
      ),
  });

// PL-M1b: recruitment, pay and the player's immediate actions.
export type RecruitmentData = Schemas['RecruitmentOut'];
export type Recruit = Schemas['RecruitOut'];
export type Pool = Schemas['PoolOut'];
export type Offer = Schemas['OfferOut'];
export type OfferHint = Schemas['OfferHintOut'];
export type ActionBody =
  | Schemas['OpenSearchIn']
  | Schemas['CloseSearchIn']
  | Schemas['MeetIn']
  | Schemas['CheckIn']
  | Schemas['MakeOfferIn']
  | Schemas['WithdrawOfferIn']
  | Schemas['SetPayPolicyIn']
  | Schemas['PromoteIn']
  | Schemas['ChangeRoleIn'];

export const useRecruitment = (slug: string) =>
  useQuery({
    queryKey: ['recruitment', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/recruitment', { params: { path: { slug } } })),
  });

export const useOfferHint = (slug: string, candidateId: number, monthlyCents: number) =>
  useQuery({
    queryKey: ['offer-hint', slug, candidateId, monthlyCents],
    enabled: candidateId > 0 && monthlyCents > 0,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/recruitment/offer-hint', {
          params: {
            path: { slug },
            query: { candidate_id: candidateId, monthly_cents: monthlyCents },
          },
        }),
      ),
  });

/** One immediate action (TST ADR-0014): every screen that shows its effects refetches. */
export function useAct(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: ActionBody) =>
      unwrap(await api.POST('/api/saves/{slug}/actions', { params: { path: { slug } }, body })),
    onSettled: () => {
      invalidateCouncil(client, slug); // PL-M6: claims, losses and promotions move it
      for (const key of [
        'recruitment',
        'people',
        'state',
        'offer-hint',
        'organisation',
        'seats',
        'map',
      ]) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
    },
  });
}

// PL-M2: the organisation's structure and seats, and the player's actions on them (the same
// immediate-action endpoint as PL-M1b's).
export type Organisation = Schemas['OrganisationOut'];
export type OrgUnit = Schemas['UnitOut'];
export type Placement = Schemas['PlacementOut'];
export type Seat = Schemas['SeatOut'];
export type Plan = Schemas['PlanOut'];
export type OrgActionBody =
  | Schemas['CreateUnitIn']
  | Schemas['RenameUnitIn']
  | Schemas['DissolveUnitIn']
  | Schemas['SetUnitLeaderIn']
  | Schemas['MoveMemberIn']
  | Schemas['SetCompartmentIn']
  | Schemas['AppointSeatIn']
  | Schemas['VacateSeatIn']
  | Schemas['SetAuthorityIn']
  | Schemas['OpenPlanIn']
  | Schemas['ClosePlanIn'];

export const useOrganisation = (slug: string) =>
  useQuery({
    queryKey: ['organisation', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/organisation', { params: { path: { slug } } })),
  });

export const useSeats = (slug: string) =>
  useQuery({
    queryKey: ['seats', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/seats', { params: { path: { slug } } })),
  });

export function useOrgAction(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: OrgActionBody) =>
      unwrap(await api.POST('/api/saves/{slug}/actions', { params: { path: { slug } }, body })),
    onSettled: () => {
      invalidateCouncil(client, slug); // PL-M6: claims, losses and promotions move it
      for (const key of [
        'organisation',
        'seats',
        'people',
        'state',
        'map',
        'sites',
        ...LOGISTICS_KEYS,
      ]) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
    },
  });
}

// PL-M3b: products and supply. The supply chain (the requires-graph), sites and markets, a
// site's or a product's Explain, and the site actions (the same immediate-action endpoint).
export type SupplyChain = Schemas['SupplyChainOut'];
export type SitesData = Schemas['SitesOut'];
export type Site = Schemas['SiteOut'];
export type Market = Schemas['MarketOut'];
export type MarketProduct = Schemas['MarketProductOut'];
export type SupplyExplain = Schemas['SupplyExplainOut'];
export type SiteExplainKind = 'output' | 'quality';
export type SupplyActionBody =
  | Schemas['OpenSiteIn']
  | Schemas['UpgradeSiteIn']
  | Schemas['CloseSiteIn']
  | Schemas['AssignSiteCrewIn']
  | Schemas['SetSitePlanIn']
  | Schemas['SetSellCapIn']
  | Schemas['SetCutIn']; // PL-M7d

const SUPPLY_KEYS = [
  'supply-chain',
  'sites',
  'markets',
  'supply-explain',
  'imports', // PL-M7c: a month moves imports in transit, arrivals and offers
  'landed-cost',
  'market-quality', // PL-M7d
  'quality-explain',
] as const;

export const useSupplyChain = (slug: string) =>
  useQuery({
    queryKey: ['supply-chain', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/supply-chain', { params: { path: { slug } } })),
  });

/** PL-M12: a precursor's cost, risk and tracking explained, or a substitution family's lead. */
export const usePrecursorExplain = (slug: string, node: string) =>
  useQuery({
    queryKey: ['supply-explain', slug, 'precursor', node],
    retry: false,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/supply-chain/{node}/explain', {
          params: { path: { slug, node } },
        }),
      ),
  });

export const useSites = (slug: string) =>
  useQuery({
    queryKey: ['sites', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/sites', { params: { path: { slug } } })),
  });

export const useMarkets = (slug: string) =>
  useQuery({
    queryKey: ['markets', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/markets', { params: { path: { slug } } })),
  });

export const useSiteExplain = (
  slug: string,
  siteId: number,
  what: SiteExplainKind,
  enabled: boolean,
) =>
  useQuery({
    queryKey: ['supply-explain', slug, 'site', siteId, what],
    enabled,
    retry: false,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/sites/{site_id}/explain/{what}', {
          params: { path: { slug, site_id: siteId, what } },
        }),
      ),
  });

export const useMarginExplain = (slug: string, market: string, product: string, enabled: boolean) =>
  useQuery({
    queryKey: ['supply-explain', slug, 'margin', market, product],
    enabled,
    retry: false,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/markets/{market}/products/{product}/explain/margin', {
          params: { path: { slug, market, product } },
        }),
      ),
  });

// PL-M7d: cut levels, reputation and harm bands, and their Explain.
export type MarketQuality = Schemas['MarketQualityOut'];
export type Reputation = Schemas['ReputationOut'];
export type ReputationExplain = Schemas['ReputationExplainOut'];
export type HarmExplain = Schemas['HarmExplainOut'];
export type CutLevel = Schemas['SetCutIn']['level'];

export const useMarketQuality = (slug: string) =>
  useQuery({
    queryKey: ['market-quality', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/market-quality', { params: { path: { slug } } })),
  });

export const useReputationExplain = (slug: string, market: string, product: string) =>
  useQuery({
    queryKey: ['quality-explain', slug, 'reputation', market, product],
    retry: false,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/markets/{market}/products/{product}/explain/reputation', {
          params: { path: { slug, market, product } },
        }),
      ),
  });

export const useHarmExplain = (slug: string, market: string) =>
  useQuery({
    queryKey: ['quality-explain', slug, 'harm', market],
    retry: false,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/markets/{market}/explain/harm', {
          params: { path: { slug, market } },
        }),
      ),
  });

/** Invalidated after a month: the supply screens show last month's numbers. */
export function invalidateSupply(client: ReturnType<typeof useQueryClient>, slug: string) {
  for (const key of [...SUPPLY_KEYS, ...LOGISTICS_KEYS]) {
    void client.invalidateQueries({ queryKey: [key, slug] });
  }
}

export function useSupplyAction(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: SupplyActionBody) =>
      unwrap(await api.POST('/api/saves/{slug}/actions', { params: { path: { slug } }, body })),
    onSettled: () => {
      invalidateCouncil(client, slug); // PL-M6: claims, losses and promotions move it
      invalidateSupply(client, slug);
      for (const key of ['map', 'organisation', 'state']) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
    },
  });
}

// PL-M4: the two books, fronts, financiers and loans, pay owed and the leader's account, with
// Explain on every number; the books actions use the same immediate-action endpoint.
export type BooksData = Schemas['BooksOut'];
export type BookData = Schemas['BookOut'];
export type Front = Schemas['FrontOut'];
export type FrontType = Schemas['FrontTypeOut'];
export type Financier = Schemas['FinancierOut'];
export type Loan = Schemas['LoanOut'];
export type BooksExplain = Schemas['BooksExplainOut'];
export type AccountExplain = Schemas['AccountExplainOut'];
export type FrontExplainKind = 'laundering' | 'exposure';
export type BooksActionBody =
  | Schemas['BuyFrontIn']
  | Schemas['SellFrontIn']
  | Schemas['SetLaunderingIn']
  | Schemas['PayLeaderIn']
  | Schemas['PayBackIn']
  | Schemas['BorrowIn']
  | Schemas['RepayIn'];

const BOOKS_KEYS = ['books', 'books-explain'] as const;

/** Invalidated after a month and after every books action. */
export function invalidateBooks(client: ReturnType<typeof useQueryClient>, slug: string) {
  for (const key of BOOKS_KEYS) void client.invalidateQueries({ queryKey: [key, slug] });
}

export const useBooks = (slug: string) =>
  useQuery({
    queryKey: ['books', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/books', { params: { path: { slug } } })),
  });

export const useAccountExplain = (slug: string, code: string, enabled: boolean) =>
  useQuery({
    queryKey: ['books-explain', slug, 'account', code],
    enabled,
    retry: false,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/books/explain/account/{code}', {
          params: { path: { slug, code } },
        }),
      ),
  });

export const useFrontExplain = (
  slug: string,
  frontId: number,
  what: FrontExplainKind,
  enabled: boolean,
) =>
  useQuery({
    queryKey: ['books-explain', slug, 'front', frontId, what],
    enabled,
    retry: false,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/books/fronts/{front_id}/explain/{what}', {
          params: { path: { slug, front_id: frontId, what } },
        }),
      ),
  });

export const useLoanExplain = (slug: string, loanId: number, enabled: boolean) =>
  useQuery({
    queryKey: ['books-explain', slug, 'loan', loanId],
    enabled,
    retry: false,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/books/loans/{loan_id}/explain', {
          params: { path: { slug, loan_id: loanId } },
        }),
      ),
  });

// PL-M10c: product inventory at mean cost, by product
export const useInventoryExplain = (slug: string, enabled: boolean) =>
  useQuery({
    queryKey: ['books-explain', slug, 'inventory'],
    enabled,
    retry: false,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/books/inventory/explain', {
          params: { path: { slug } },
        }),
      ),
  });

export const usePayOwedExplain = (slug: string, enabled: boolean) =>
  useQuery({
    queryKey: ['books-explain', slug, 'pay-owed'],
    enabled,
    retry: false,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/books/pay-owed/explain', {
          params: { path: { slug } },
        }),
      ),
  });

export function useBooksAction(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: BooksActionBody) =>
      unwrap(await api.POST('/api/saves/{slug}/actions', { params: { path: { slug } }, body })),
    onSettled: () => {
      invalidateCouncil(client, slug); // PL-M6: claims, losses and promotions move it
      invalidateBooks(client, slug);
      for (const key of ['map', 'state', 'explain']) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
    },
  });
}

// PL-M3c: logistics. The route catalogue with each route's terms, Shipments (fixtures in
// transit, named results, the month's flow and cash), a route's Explain, and the route actions
// (the same immediate-action endpoint).
export type RouteData = Schemas['RouteOut'];
export type ShipmentsData = Schemas['ShipmentsOut'];
export type Consignment = Schemas['ConsignmentOut'];
export type ShipmentResult = Schemas['ResultOut'];
export type FlowRow = Schemas['FlowRowOut'];
export type RouteExplain = Schemas['RouteExplainOut'];
export type RouteExplainKind = RouteExplain['kind'];
export type MapRoute = Schemas['MapRouteOut'];
export type LogisticsActionBody =
  | Schemas['OpenRouteIn']
  | Schemas['CloseRouteIn']
  | Schemas['AssignRouteCrewIn']
  | Schemas['SetRouteLoadIn']
  | Schemas['SetRouteCashIn'];

const LOGISTICS_KEYS = ['routes', 'shipments', 'route-explain'] as const;

export const useRoutes = (slug: string) =>
  useQuery({
    queryKey: ['routes', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/routes', { params: { path: { slug } } })),
  });

export const useShipments = (slug: string) =>
  useQuery({
    queryKey: ['shipments', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/shipments', { params: { path: { slug } } })),
  });

export const useRouteExplain = (
  slug: string,
  routeId: number,
  what: RouteExplainKind,
  enabled: boolean,
) =>
  useQuery({
    queryKey: ['route-explain', slug, routeId, what],
    enabled,
    retry: false,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/routes/{route_id}/explain/{what}', {
          params: { path: { slug, route_id: routeId, what } },
        }),
      ),
  });

export function useLogisticsAction(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: LogisticsActionBody) =>
      unwrap(await api.POST('/api/saves/{slug}/actions', { params: { path: { slug } }, body })),
    onSettled: () => {
      invalidateCouncil(client, slug); // PL-M6: the council's KPIs move with the dirty cash
      for (const key of [...LOGISTICS_KEYS, 'map', 'world', 'state', 'organisation', 'sites']) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
    },
  });
}

// --- PL-M6: the council ------------------------------------------------------------------------

export type CouncilData = Schemas['CouncilOut'];
export type CouncilMember = Schemas['CouncilMemberOut'];
export type Motion = Schemas['MotionOut'];
export type CouncilSeat = Schemas['CouncilSeatOut'];
export type CouncilExplain = Schemas['CouncilExplainOut'];
export type CouncilActionBody =
  | Schemas['AppointHolderIn']
  | Schemas['RemoveHolderIn']
  | Schemas['ProposeIn']
  | Schemas['LobbyIn']
  | Schemas['CastVoteIn'];
export type CouncilExplainTarget =
  | { kind: 'confidence'; personId: number }
  | { kind: 'tribute'; plazaId: number }
  | { kind: 'motion'; motionId: number };

const COUNCIL_KEYS = ['council', 'council-explain'] as const;
const HEAT_KEYS = ['heat', 'heat-explain'] as const; // PL-M5a
const AGENCY_KEYS = ['agency', 'agency-explain', 'cases', 'case-explain'] as const; // PL-M5b

/** Invalidated after a month and after every action (a claim or a member's loss moves it). */
export function invalidateCouncil(client: ReturnType<typeof useQueryClient>, slug: string) {
  for (const key of COUNCIL_KEYS) void client.invalidateQueries({ queryKey: [key, slug] });
  // PL-M5a: heat moves with every month, and its Explain with every action, as the council does
  for (const key of HEAT_KEYS) void client.invalidateQueries({ queryKey: [key, slug] });
  // PL-M5b: the agency and cases move with every month and with responses and suspect actions
  for (const key of AGENCY_KEYS) void client.invalidateQueries({ queryKey: [key, slug] });
}

export const useCouncil = (slug: string) =>
  useQuery({
    queryKey: ['council', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/council', { params: { path: { slug } } })),
  });

async function fetchCouncilExplain(slug: string, t: CouncilExplainTarget) {
  switch (t.kind) {
    case 'confidence':
      return unwrap(
        await api.GET('/api/saves/{slug}/council/explain/confidence/{person_id}', {
          params: { path: { slug, person_id: t.personId } },
        }),
      );
    case 'tribute':
      return unwrap(
        await api.GET('/api/saves/{slug}/council/explain/tribute/{plaza_id}', {
          params: { path: { slug, plaza_id: t.plazaId } },
        }),
      );
    default:
      return unwrap(
        await api.GET('/api/saves/{slug}/council/motions/{motion_id}/explain', {
          params: { path: { slug, motion_id: t.motionId } },
        }),
      );
  }
}

export const useCouncilExplain = (slug: string, target: CouncilExplainTarget | null) =>
  useQuery({
    queryKey: ['council-explain', slug, target],
    enabled: target !== null,
    retry: false,
    queryFn: async () => fetchCouncilExplain(slug, target as CouncilExplainTarget),
  });

export function useCouncilAction(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: CouncilActionBody) =>
      unwrap(await api.POST('/api/saves/{slug}/actions', { params: { path: { slug } }, body })),
    onSettled: () => {
      invalidateCouncil(client, slug);
      invalidateBooks(client, slug);
      for (const key of ['map', 'state', 'explain', 'plaza-explain']) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
    },
  });
}

// --- PL-M5a: heat ------------------------------------------------------------------------------

export type HeatData = Schemas['HeatOut'];
export type HeatRecord = Schemas['HeatRecordOut'];
export type OrganisationHeat = Schemas['OrganisationHeatOut'];
export type PlazaHeat = Schemas['PlazaHeatOut'];
export type HeatShare = Schemas['HeatShareOut'];
export type HeatExplainTarget =
  | { kind: 'organisation' }
  | { kind: 'press' }
  | { kind: 'plaza'; plazaId: number }
  | { kind: 'person' | 'site' | 'route'; id: number };

export const useHeat = (slug: string) =>
  useQuery({
    queryKey: ['heat', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/heat', { params: { path: { slug } } })),
  });

/** One Explain payload, normalised: a band, trends where the subject has them, and shares. */
export interface HeatExplainData {
  band: string;
  month: string | null;
  year: string | null;
  shares: HeatShare[];
  hottest: OrganisationHeat['hottest'];
}

async function fetchHeatExplain(slug: string, t: HeatExplainTarget): Promise<HeatExplainData> {
  switch (t.kind) {
    case 'organisation': {
      const o = unwrap(
        await api.GET('/api/saves/{slug}/heat/explain/organisation', {
          params: { path: { slug } },
        }),
      );
      return { band: o.band, month: o.month, year: o.year, shares: o.shares, hottest: o.hottest };
    }
    case 'press': {
      const r = unwrap(
        await api.GET('/api/saves/{slug}/heat/explain/press', { params: { path: { slug } } }),
      );
      return { band: r.band, month: r.month, year: r.year, shares: r.shares, hottest: [] };
    }
    case 'plaza': {
      const p = unwrap(
        await api.GET('/api/saves/{slug}/heat/explain/plaza/{plaza_id}', {
          params: { path: { slug, plaza_id: t.plazaId } },
        }),
      );
      return { band: p.band, month: null, year: null, shares: p.shares, hottest: [] };
    }
    default: {
      const r = unwrap(
        await api.GET('/api/saves/{slug}/heat/explain/{level}/{target_id}', {
          params: { path: { slug, level: t.kind, target_id: t.id } },
        }),
      );
      return { band: r.band, month: r.month, year: r.year, shares: r.shares, hottest: [] };
    }
  }
}

export const useHeatExplain = (slug: string, target: HeatExplainTarget | null) =>
  useQuery({
    queryKey: ['heat-explain', slug, target],
    enabled: target !== null,
    retry: false,
    queryFn: async () => fetchHeatExplain(slug, target as HeatExplainTarget),
  });

// --- PL-M5b: the agency and cases -------------------------------------------------------------

export type AgencyData = Schemas['AgencyOut'];
export type AgencyWarning = Schemas['WarningOut'];
export type TermBand = Schemas['TermBandOut'];
export type CasesData = Schemas['CasesOut'];
export type CaseRow = Schemas['CaseOut'];
export type CaseExplain = Schemas['CaseExplainOut'];
export type Suspicion = Schemas['SuspicionOut'];
export type EnforcementActionBody =
  | Schemas['RespondCaseIn']
  | Schemas['ReassignSuspectIn']
  | Schemas['CutOutIn']
  | Schemas['ExpelIn'];

export const useAgency = (slug: string) =>
  useQuery({
    queryKey: ['agency', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/agency', { params: { path: { slug } } })),
  });

export type TargetKind = 'organisation' | 'person' | 'site' | 'route' | 'front';

export const useAgencyExplain = (slug: string, target: { kind: TargetKind; id: number } | null) =>
  useQuery({
    queryKey: ['agency-explain', slug, target],
    enabled: target !== null,
    retry: false,
    queryFn: async () => {
      const t = target as { kind: TargetKind; id: number };
      return unwrap(
        await api.GET('/api/saves/{slug}/agency/explain/{kind}/{target_id}', {
          params: { path: { slug, kind: t.kind, target_id: t.id } },
        }),
      );
    },
  });

export const useCases = (slug: string) =>
  useQuery({
    queryKey: ['cases', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/cases', { params: { path: { slug } } })),
  });

export const useCaseExplain = (slug: string, caseId: number | null) =>
  useQuery({
    queryKey: ['case-explain', slug, caseId],
    enabled: caseId !== null,
    retry: false,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/cases/{case_id}/explain', {
          params: { path: { slug, case_id: caseId as number } },
        }),
      ),
  });

export function useEnforcementAction(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: EnforcementActionBody) =>
      unwrap(await api.POST('/api/saves/{slug}/actions', { params: { path: { slug } }, body })),
    onSettled: () => {
      invalidateCouncil(client, slug);
      invalidateBooks(client, slug);
      for (const key of ['state', 'people', 'organisation', 'seats', 'explain']) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
    },
  });
}

// PL-M7a: rivals, World news and History (read only; bands, ranges and names).
export type RivalRow = Schemas['RivalOut'];
export type RivalPage = Schemas['RivalPageOut'];
export type NewsItem = Schemas['MoveOut'];
export type HistoryItem = Schemas['HistoryOut'];

export const useRivals = (slug: string) =>
  useQuery({
    queryKey: ['rivals', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/rivals', { params: { path: { slug } } })),
  });

export const useRival = (slug: string, rivalId: number) =>
  useQuery({
    queryKey: ['rival', slug, rivalId],
    retry: false,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/rivals/{rival_id}', {
          params: { path: { slug, rival_id: rivalId } },
        }),
      ),
  });

export const useWorldNews = (slug: string, orgId: number | null, action: string | null) =>
  useQuery({
    queryKey: ['news', slug, orgId, action],
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/news', {
          params: {
            path: { slug },
            query: { org_id: orgId ?? undefined, action: action ?? undefined },
          },
        }),
      ),
  });

export const useHistory = (slug: string) =>
  useQuery({
    queryKey: ['history', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/history', { params: { path: { slug } } })),
  });

// PL-M8: the Inbox, answers, texts, storylines and History's events (words and described
// choices from the API; nothing computed here).
export type InboxData = Schemas['InboxOut'];
export type GameEventItem = Schemas['GameEventOut'];
export type EventChoiceItem = Schemas['EventChoiceOut'];
export type TextItem = Schemas['TextOut'];
export type StorylineItem = Schemas['StorylineOut'];
export type TextKindName =
  | 'field_report'
  | 'council_minutes'
  | 'tip'
  | 'year_end_report'
  | 'monthly_digest'
  | 'sitdown_report'; // PL-M17, PL-M15

export function invalidateEvents(client: ReturnType<typeof useQueryClient>, slug: string) {
  for (const key of ['inbox', 'texts', 'storylines', 'event-history']) {
    void client.invalidateQueries({ queryKey: [key, slug] });
  }
  void client.invalidateQueries({ queryKey: ['llm'] }); // the meter
}

export const useInbox = (slug: string) =>
  useQuery({
    queryKey: ['inbox', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/inbox', { params: { path: { slug } } })),
  });

export function useAnswerEvent(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async ({ eventId, choice }: { eventId: number; choice: string }) =>
      unwrap(
        await api.POST('/api/saves/{slug}/events/{event_id}/answer', {
          params: { path: { slug, event_id: eventId } },
          body: { choice },
        }),
      ),
    onSuccess: (out) => announce(out.achievements_earned), // PL-M9d: the toast
    onSettled: () => {
      invalidatePresentation(client, slug); // PL-M9d
      invalidateEvents(client, slug);
      invalidateCouncil(client, slug);
      invalidateBooks(client, slug);
      for (const key of ['state', 'people', 'organisation', 'explain', 'map', 'rivals']) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
      for (const key of ['wars', 'war', 'war-explain', 'alliances']) {
        void client.invalidateQueries({ queryKey: [key, slug] }); // PL-M8b: war events
      }
    },
  });
}

// PL-M7b: wars and alliances. A rival's side is an estimate; the player's is exact.
export type War = Schemas['WarOut'];
export type WarFront = Schemas['WarFrontOut'];
export type WarSide = Schemas['WarSideOut'];
export type WarExplain = Schemas['WarExplainOut'];
export type WarExplainKind = 'strength' | 'shift';
export type Alliance = Schemas['AllianceOut'];
export type ConflictActionBody =
  | Schemas['SetWarIntensityIn']
  | Schemas['SetWarSpendingIn']
  | Schemas['ProposeTruceIn']
  | Schemas['AnswerTruceIn']
  | Schemas['ProposeAllianceIn']
  | Schemas['AnswerAllianceIn'] // PL-M14
  | Schemas['BreakAllianceIn'];

export const useWars = (slug: string) =>
  useQuery({
    queryKey: ['wars', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/wars', { params: { path: { slug } } })),
  });

export const useWar = (slug: string, warId: number) =>
  useQuery({
    queryKey: ['war', slug, warId],
    retry: false,
    enabled: warId > 0,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/wars/{war_id}', {
          params: { path: { slug, war_id: warId } },
        }),
      ),
  });

export const useWarExplain = (
  slug: string,
  warId: number,
  target: { kind: WarExplainKind; plazaId: number; orgId?: number } | null,
) =>
  useQuery({
    queryKey: ['war-explain', slug, warId, target],
    enabled: target !== null,
    retry: false,
    queryFn: async () => {
      const t = target as { kind: WarExplainKind; plazaId: number; orgId?: number };
      if (t.kind === 'strength') {
        return unwrap(
          await api.GET('/api/saves/{slug}/wars/{war_id}/explain/strength/{plaza_id}', {
            params: {
              path: { slug, war_id: warId, plaza_id: t.plazaId },
              query: { org_id: t.orgId },
            },
          }),
        );
      }
      return unwrap(
        await api.GET('/api/saves/{slug}/wars/{war_id}/explain/shift/{plaza_id}', {
          params: { path: { slug, war_id: warId, plaza_id: t.plazaId } },
        }),
      );
    },
  });

export const useAlliances = (slug: string) =>
  useQuery({
    queryKey: ['alliances', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/alliances', { params: { path: { slug } } })),
  });

// PL-M14: the world's regions, the joins between them and alliances offered.
export type World = Schemas['WorldOut'];
export type Region = Schemas['WorldRegionOut'];
export const useWorld = (slug: string) =>
  useQuery({
    queryKey: ['world', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/world', { params: { path: { slug } } })),
  });

export function useConflictAction(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: ConflictActionBody) =>
      unwrap(await api.POST('/api/saves/{slug}/actions', { params: { path: { slug } }, body })),
    onSettled: () => {
      invalidateCouncil(client, slug);
      for (const key of [
        'wars',
        'war',
        'war-explain',
        'alliances',
        'rivals',
        'rival',
        'map',
        'world',
      ]) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
    },
  });
}

// PL-M7c: cocaine imports. A producer's reliability and price level are hidden: the panel
// shows its record, this month's offer and the landed cost's range only.
export type Imports = Schemas['ImportsOut'];
export type Producer = Schemas['ProducerOut'];
export type ImportLane = Schemas['LaneOut'];
export type ImportStock = Schemas['ImportStockOut'];
export type ImportInTransit = Schemas['ImportOut'];
export type ImportResult = Schemas['ImportResultOut'];
export type LandedCost = Schemas['LandedCostOut'];
export type ImportsActionBody = Schemas['BuyImportIn'];

export const useImports = (slug: string) =>
  useQuery({
    queryKey: ['imports', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/imports', { params: { path: { slug } } })),
  });

export const useLandedCost = (
  slug: string,
  target: { producerId: number; lane: string; plazaId: number } | null,
) =>
  useQuery({
    queryKey: ['landed-cost', slug, target],
    enabled: target !== null,
    queryFn: async () => {
      if (target === null) throw new Error('choose a lane and a delivery plaza');
      const t = target;
      return unwrap(
        await api.GET('/api/saves/{slug}/imports/offers/{producer_id}/explain/landed-cost', {
          params: {
            path: { slug, producer_id: t.producerId },
            query: { lane: t.lane, plaza: t.plazaId },
          },
        }),
      );
    },
  });

export function useImportsAction(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: ImportsActionBody) =>
      unwrap(await api.POST('/api/saves/{slug}/actions', { params: { path: { slug } }, body })),
    onSettled: () => {
      invalidateCouncil(client, slug);
      for (const key of ['imports', 'landed-cost', 'sites', 'shipments', 'supply-chain']) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
    },
  });
}

export const useTexts = (slug: string, kind: TextKindName | null) =>
  useQuery({
    queryKey: ['texts', slug, kind],
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/texts', {
          params: { path: { slug }, query: { kind: kind ?? undefined } },
        }),
      ),
  });

export const useStorylines = (slug: string) =>
  useQuery({
    queryKey: ['storylines', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/storylines', { params: { path: { slug } } })),
  });

export const useEventHistory = (slug: string, year: number | null) =>
  useQuery({
    queryKey: ['event-history', slug, year],
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/history/events', {
          params: { path: { slug }, query: { year: year ?? undefined } },
        }),
      ),
  });

// PL-M17: delegation. The Automation screen, the monthly digest and Holiday. Every figure, fit
// band and reason comes from the API; the front end only lays it out.
export type AutomationData = Schemas['AutomationOut'];
export type AutomationArea = Schemas['AreaOut'];
export type AutomationPerson = Schemas['PersonOut'];
export type AutomationProposal = Schemas['ProposalOut'];
export type AutomationKpi = Schemas['KpiOut'];
export type DigestData = Schemas['DigestOut'];
export type HolidayData = Schemas['HolidayOut'];
export type HolidayBody = Schemas['HolidayIn'];
export type HolidayStep = Schemas['HolidayStepOut'];
export type HolidaySummary = Schemas['HolidaySummaryOut'];
export type AutomationActionBody =
  | Schemas['SetAreaOwnerIn']
  | Schemas['AutomateAllIn']
  | Schemas['SetAreaLimitIn']
  | Schemas['SetAreaPriorityIn']
  | Schemas['SetAreaOptionsIn']
  | Schemas['SetGuardrailIn']
  | Schemas['AnswerProposalIn']
  | Schemas['SetOwnerTemperIn']; // PL-M18

export function invalidateAutomation(client: ReturnType<typeof useQueryClient>, slug: string) {
  for (const key of ['automation', 'digest', 'holiday']) {
    void client.invalidateQueries({ queryKey: [key, slug] });
  }
}

export const useAutomation = (slug: string) =>
  useQuery({
    queryKey: ['automation', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/automation', { params: { path: { slug } } })),
  });

export const useDigest = (slug: string, enabled: boolean) =>
  useQuery({
    queryKey: ['digest', slug],
    enabled,
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/digest', { params: { path: { slug } } })),
  });

export function useAutomationAction(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: AutomationActionBody) =>
      unwrap(await api.POST('/api/saves/{slug}/actions', { params: { path: { slug } }, body })),
    onSettled: () => {
      invalidateAutomation(client, slug);
      invalidateCouncil(client, slug); // seats and ego move with an area
      invalidateSupply(client, slug);
      invalidateBooks(client, slug);
      invalidateEvents(client, slug);
      for (const key of ['state', 'people', 'organisation', 'seats', 'recruitment', 'shipments']) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
    },
  });
}

export const useHoliday = (slug: string) =>
  useQuery({
    queryKey: ['holiday', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/holiday', { params: { path: { slug } } })),
  });

export function useStartHoliday(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: HolidayBody) =>
      unwrap(await api.POST('/api/saves/{slug}/holiday', { params: { path: { slug } }, body })),
    onSuccess: (out) => client.setQueryData(['holiday', slug], out),
  });
}

/** One month of a Holiday: the same month Continue plays, then the interruption check. */
export async function stepHoliday(slug: string): Promise<HolidayStep> {
  return unwrap(await api.POST('/api/saves/{slug}/holiday/step', { params: { path: { slug } } }));
}

export async function stopHoliday(slug: string): Promise<HolidayData> {
  return unwrap(await api.POST('/api/saves/{slug}/holiday/stop', { params: { path: { slug } } }));
}

// --- PL-M16: influence -------------------------------------------------------------------------
// Reach by plaza and institution type, with Explain on each line; set_reach uses the same
// immediate-action endpoint. Levels, costs and bands only: no hidden value reaches the client.

export type InfluenceData = Schemas['InfluenceOut'];
export type PlazaReach = Schemas['PlazaReachOut'];
export type ReachLine = Schemas['ReachLineOut'];
export type InfluenceExplain = Schemas['InfluenceExplainOut'];
export type ReachExplainLine = Schemas['ReachExplainLineOut'];
export type InfluenceActionBody = Schemas['SetReachIn'];

/** Invalidated after a month and after every influence action. */
export function invalidateInfluence(client: ReturnType<typeof useQueryClient>, slug: string) {
  for (const key of ['influence', 'influence-explain']) {
    void client.invalidateQueries({ queryKey: [key, slug] });
  }
}

export const useInfluence = (slug: string) =>
  useQuery({
    queryKey: ['influence', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/influence', { params: { path: { slug } } })),
  });

export const useInfluenceExplain = (
  slug: string,
  line: { plazaId: number; institution: string } | null,
) =>
  useQuery({
    queryKey: ['influence-explain', slug, line?.plazaId, line?.institution],
    enabled: line !== null,
    retry: false,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/influence/explain/{plaza_id}/{institution}', {
          params: {
            path: { slug, plaza_id: line?.plazaId ?? 0, institution: line?.institution ?? '' },
          },
        }),
      ),
  });

export function useInfluenceAction(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: InfluenceActionBody) =>
      unwrap(await api.POST('/api/saves/{slug}/actions', { params: { path: { slug } }, body })),
    onSettled: () => {
      invalidateInfluence(client, slug);
      invalidateBooks(client, slug); // the monthly cost is shown with the books
      for (const key of ['state', 'inbox']) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
    },
  });
}

// PL-M18: the leader's life, the family and the succession. Every figure, band and line comes
// from the API (a minor, a potential or a chance of death never reaches the front end).
export type LeaderData = Schemas['LeaderLifeOut'];
export type FamilyData = Schemas['FamilyOut'];
export type Heir = Schemas['HeirOut'];
export type SuccessionData = Schemas['SuccessionOut'];
export type LeaderActionBody =
  | Schemas['SetLifestyleIn']
  | Schemas['SetProtectionIn']
  | Schemas['SetFamilyTimeIn']
  | Schemas['BringInHeirIn']
  | Schemas['RestIn']
  | Schemas['PushOnIn']
  | Schemas['GoToGroundIn']
  | Schemas['ContinueDynastyIn']
  | Schemas['EndCampaignIn'];

export function invalidateLeader(client: ReturnType<typeof useQueryClient>, slug: string) {
  for (const key of ['leader', 'family', 'succession']) {
    void client.invalidateQueries({ queryKey: [key, slug] });
  }
}

export const useLeader = (slug: string) =>
  useQuery({
    queryKey: ['leader', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/leader', { params: { path: { slug } } })),
  });

export const useFamily = (slug: string) =>
  useQuery({
    queryKey: ['family', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/family', { params: { path: { slug } } })),
  });

export const useSuccession = (slug: string) =>
  useQuery({
    queryKey: ['succession', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/succession', { params: { path: { slug } } })),
  });

export function useLeaderAction(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: LeaderActionBody) =>
      unwrap(await api.POST('/api/saves/{slug}/actions', { params: { path: { slug } }, body })),
    onSettled: () => {
      invalidateLeader(client, slug);
      invalidateCouncil(client, slug); // an heir brought in joins the members
      for (const key of ['state', 'people', 'organisation', 'recruitment', 'saves']) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
      void client.invalidateQueries({ queryKey: ['saves'] });
    },
  });
}

// PL-M11: the research tree. Every status, effect, range and Explain line comes from the API;
// the front end only lays it out.
export type ResearchData = Schemas['ResearchOut'];
export type ResearchBranch = Schemas['BranchOut'];
export type ResearchNode = Schemas['NodeOut'];
export type ResearchProject = Schemas['ProjectOut'];
export type ResearchExplain = Schemas['ResearchExplainOut'];
export type ResearchActionBody =
  Schemas['StartResearchIn'] | Schemas['StopResearchIn'] | Schemas['AssignResearcherIn'];

export const useResearch = (slug: string) =>
  useQuery({
    queryKey: ['research', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/research', { params: { path: { slug } } })),
  });

export const useResearchExplain = (slug: string, node: string | null) =>
  useQuery({
    queryKey: ['research-explain', slug, node],
    enabled: node !== null,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/research/{node}/explain', {
          params: { path: { slug, node: node ?? '' } },
        }),
      ),
  });

export function useResearchAction(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: ResearchActionBody) =>
      unwrap(await api.POST('/api/saves/{slug}/actions', { params: { path: { slug } }, body })),
    onSettled: () => {
      for (const key of ['research', 'research-explain', 'supply-chain', 'state', 'people']) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
      invalidateSupply(client, slug); // a researcher leaves a crew
    },
  });
}

// --- PL-M19: the legitimacy exit ----------------------------------------------------------------
// The lawful group, the exit's conditions with Explain, its result and the score. The actions use
// the same immediate-action endpoint. Shown facts and bands only: no hidden value reaches here.

export type LegitimacyData = Schemas['LegitimacyOut'];
export type ExitCondition = Schemas['ConditionOut'];
export type GroupBusiness = Schemas['BusinessOut'];
export type GroupCandidate = Schemas['GroupCandidateOut'];
export type ExitResultData = Schemas['ExitResultOut'];
export type ExitAttempt = Schemas['ExitAttemptOut'];
export type ScoreData = Schemas['ScoreOut'];
export type LegitimacyActionBody =
  | Schemas['FoundGroupIn']
  | Schemas['JoinGroupIn']
  | Schemas['LeaveGroupIn']
  | Schemas['ExpandBusinessIn']
  | Schemas['DeclareExitIn']
  | Schemas['WithdrawExitIn'];

/** Invalidated after a month and after every legitimacy action. */
export function invalidateLegitimacy(client: ReturnType<typeof useQueryClient>, slug: string) {
  for (const key of ['legitimacy', 'legitimacy-explain', 'exit', 'score']) {
    void client.invalidateQueries({ queryKey: [key, slug] });
  }
}

export const useLegitimacy = (slug: string) =>
  useQuery({
    queryKey: ['legitimacy', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/legitimacy', { params: { path: { slug } } })),
    refetchOnMount: 'always', // an action on another screen (the books, a loan) moves it too
  });

export const useLegitimacyExplain = (slug: string, subject: string | null) =>
  useQuery({
    queryKey: ['legitimacy-explain', slug, subject],
    enabled: subject !== null,
    retry: false,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/saves/{slug}/legitimacy/explain/{subject}', {
          params: { path: { slug, subject: subject ?? '' } },
        }),
      ),
  });

export const useExitResult = (slug: string) =>
  useQuery({
    queryKey: ['exit', slug],
    retry: false,
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/exit', { params: { path: { slug } } })),
  });

export const useScore = (slug: string, enabled = true) =>
  useQuery({
    queryKey: ['score', slug],
    enabled,
    retry: false,
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/score', { params: { path: { slug } } })),
  });

export function useLegitimacyAction(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: LegitimacyActionBody) =>
      unwrap(await api.POST('/api/saves/{slug}/actions', { params: { path: { slug } }, body })),
    onSettled: () => {
      invalidateLegitimacy(client, slug);
      invalidateBooks(client, slug); // expansions are paid from clean cash
      for (const key of ['state', 'inbox']) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
    },
  });
}

// --- PL-M15: sit-downs ----------------------------------------------------------------------------
// The open sit-down, who the leader can sit down with, agreements and results. The actions use the
// same immediate-action endpoint. No chance, bar or patience reaches here.

export type SitdownsData = Schemas['SitdownsOut'];
export type OpenSitdownData = Schemas['SitdownOut'];
export type SitdownActionBody =
  Schemas['OpenSitdownIn'] | Schemas['SitdownRoundIn'] | Schemas['CloseSitdownIn'];

export const useSitdowns = (slug: string) =>
  useQuery({
    queryKey: ['sitdowns', slug],
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/sitdowns', { params: { path: { slug } } })),
    refetchOnMount: 'always', // a war, a route or a motion on another screen moves the list
  });

export function useSitdownAction(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: SitdownActionBody) =>
      unwrap(await api.POST('/api/saves/{slug}/actions', { params: { path: { slug } }, body })),
    onSettled: () => {
      invalidateSupply(client, slug); // an agreed price or toll
      invalidateCouncil(client, slug);
      invalidateLeader(client, slug); // energy
      for (const key of [
        'sitdowns',
        'state',
        'inbox',
        'wars',
        'war',
        'alliances',
        'rivals',
        'rival',
      ]) {
        void client.invalidateQueries({ queryKey: [key, slug] });
      }
    },
  });
}
