// Server-state hooks over the generated client (TST ADR-0009). No game logic here: every
// number comes from the API; the front end only formats it.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, type Schemas } from '../api/client';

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
      void client.invalidateQueries({ queryKey: ['explain', slug] });
      void client.invalidateQueries({ queryKey: ['people', slug] });
      void client.invalidateQueries({ queryKey: ['organisation', slug] });
      void client.invalidateQueries({ queryKey: ['seats', slug] });
      void client.invalidateQueries({ queryKey: ['saves'] });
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

/** The territory map (PL-M0b): static data now, so it is fetched once per save. */
export const useMap = (slug: string) =>
  useQuery({
    queryKey: ['map', slug],
    staleTime: Infinity,
    queryFn: async () =>
      unwrap(await api.GET('/api/saves/{slug}/map', { params: { path: { slug } } })),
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

// PL-M2: the organisation's structure and seats, and the player's actions on them.
export type Organisation = Schemas['OrganisationOut'];
export type OrgUnit = Schemas['UnitOut'];
export type Placement = Schemas['PlacementOut'];
export type Seat = Schemas['SeatOut'];
export type OrgActionBody =
  | Schemas['CreateUnitIn']
  | Schemas['RenameUnitIn']
  | Schemas['DissolveUnitIn']
  | Schemas['SetUnitLeaderIn']
  | Schemas['MoveMemberIn']
  | Schemas['SetCompartmentIn']
  | Schemas['AppointSeatIn']
  | Schemas['VacateSeatIn']
  | Schemas['SetAuthorityIn'];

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
    onSuccess: (org) => {
      client.setQueryData(['organisation', slug], org);
      void client.invalidateQueries({ queryKey: ['seats', slug] });
    },
  });
}
