"""The research phase (PL-M11; ADR PL-0014 section 7): in the progress slot after `imports`,
before `production`. Researchers who left leave their projects; the player's projects pay and
progress, gated on dirty cash at home (unpaid months recorded as PL-0020 records them); then,
with `research.rivals_enabled`, each active rival's projects do the same from its own dirty
cash (a tier III completed is a World news line naming the branch only), and in December
a rival with nothing running picks a project (stream `rival_research`).
With `research.enabled` off, or nothing running and nothing to choose, nothing happens.
"""

from __future__ import annotations

from simcore.kernel.calendar import turn_to_ym
from simcore.turn import TurnContext

from plaza.sim.books_month import dirty_cash_of
from plaza.sim.books_state import Books, Unpaid
from plaza.sim.data_models import GameData
from plaza.sim.precursors.race import first_item, newly_first, rival_start
from plaza.sim.research.projects import tidy_researchers, work_month
from plaza.sim.research.rivals import choose, start
from plaza.sim.research.state import Research
from plaza.sim.rivals import dirty_cash, monthly_costs
from plaza.sim.rivals_ai import _news
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.unpaid import record_unpaid

DECEMBER = 12  # tunable-exempt: the month rivals choose
MAJOR_TIER = 3  # tunable-exempt: a rival's completed tier III node is World news


def research_phase(ctx: TurnContext) -> TurnContext:
    data = ctx.data
    assert isinstance(data, GameData)
    rb = data.balance.research
    if not rb.enabled:
        return ctx
    state = tidy_researchers(ctx.state)
    research = state.sub(Research)
    out = work_month(state, data, research, PLAYER_ORG_ID, dirty_cash_of(ctx.balances), rival=False)
    research = out.research
    entries = list(out.entries)
    logs = list(out.log)
    had_unpaid = any(u.kind == "research" for u in state.sub(Books).unpaid)
    if out.unpaid or had_unpaid:
        unpaid = tuple(Unpaid("research", nid, state.turn, cents) for nid, cents in out.unpaid)
        state, items = record_unpaid(state, ("research",), unpaid)
        logs += items
    if rb.rivals_enabled:
        rivals = state.sub(Rivals)
        live = {r.id for r in rivals.active()}
        for gone in sorted(
            {p.org_id for p in research.rival_projects} | {k.org_id for k in research.rival_known}
        ):
            if gone not in live:
                research = research.without_org(gone)
        december = turn_to_ym(state.turn, state.meta.start_ym)[1] == DECEMBER
        news: list[tuple[int, str]] = []  # (rival id, branch) of a tier III completed
        for rival in rivals.active():
            cash = dirty_cash(ctx.balances, rival.id)
            if research.projects_of(rival.id, rival=True):
                before = research.known_of(rival.id, rival=True)
                worked = work_month(state, data, research, rival.id, cash, rival=True)
                research = worked.research
                entries += worked.entries
                cash = worked.cash_left
                news += [
                    (rival.id, n.branch)
                    for k in research.known_of(rival.id, rival=True)
                    if k not in before
                    and (n := data.research.by_key(k.node)) is not None
                    and n.tier == MAJOR_TIER
                ]
            if december:
                node = choose(
                    state.with_sub(research), ctx.rng, data, rival, cash, monthly_costs(data, rival)
                )
                if node is not None:
                    research = start(research, rival.id, node, state.turn)
            # PL-M12: a substitution needs only its own cost in cash, any month (row 45)
            node = rival_start(state.with_sub(research), ctx.rng, data, rival, cash)
            if node is not None:
                research = start(research, rival.id, node, state.turn)
        for rid, branch in news:  # World news: the branch, never the node (SC-0008)
            label = data.research.branch(branch).label.lower()
            state = _news(
                state, rid, "research", "", 0, f"{{name}} made a major advance in {label}."
            )
    if research != state.sub(Research):
        state = state.with_sub(research)
        for org_id, family in newly_first(state, data):  # PL-M12: the first through is news
            if org_id == PLAYER_ORG_ID:
                logs.append(first_item(state.turn, family))
            else:
                text = f'{{name}} was first to work under "{family.name}".'
                state = _news(state, org_id, "research", "", 0, text)
    return ctx.with_state(state).post(*entries).log(*logs)
