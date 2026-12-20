"""The leader in custody (PL-M5b; PL-M10c sub-task 7, ADR PL-0020 section 5): the share the
leader's own work counts for. 1 at liberty; `custody.influence_bp` in custody, and
`custody.extradition_influence_bp` in the extradition era. It scales the leader's lobbying
and sit-downs (PL-M5b, `plaza.sim.council.custody_influence`) and, from PL-M10c, the
leader's weight wherever they are counted as a worker or a leader: a site's crew, a route's
crew, a plaza's presence and the leadership term of members' morale."""

from __future__ import annotations

from typing import Final

from simcore.state import CoreState

from plaza.sim.agency_state import EXTRADITION_ERAS, AgencyState, Enforcement
from plaza.sim.data_models import GameData

AT_LIBERTY: Final = 1.0
LEADER_IN_CUSTODY: Final = "the leader in custody"  # the Explain note's words


def custody_share(state: CoreState, data: GameData) -> float:
    if not state.sub(Enforcement).in_custody:
        return AT_LIBERTY
    t = data.balance.agency.custody
    era = state.sub(AgencyState).era
    bp = t.extradition_influence_bp if era in EXTRADITION_ERAS else t.influence_bp
    return bp / 10_000


def leader_share(state: CoreState, data: GameData) -> tuple[int, float]:
    """(the player's person, the share their own work counts for). PL-M18: burnt out, or gone
    to ground at a warning, the leader's own work counts for less (`leader.burnout_share_bp`,
    `leader.risk.ground_share_bp`), on top of custody's share."""
    from plaza.sim.leader.month import life_share
    from plaza.sim.structure import player_person  # not at import: state imports this

    pid = player_person(state)
    return pid, custody_share(state, data) * life_share(state, data, pid)


def custody_note_bp(state: CoreState, data: GameData, where: dict[int, int], place: int) -> int:
    """For Explain: the share in basis points the leader's own work counts for at `place`
    (a site, route or plaza id; `where` maps each member to theirs), or 0 when the leader is
    at liberty or works elsewhere."""
    from plaza.sim.structure import player_person

    leader, share = player_person(state), custody_share(state, data)  # PL-M18: custody's alone
    if share == AT_LIBERTY or where.get(leader) != place:
        return 0
    return round(share * 10_000)
