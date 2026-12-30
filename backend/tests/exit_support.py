"""PL-M19's test games: a pure game whose books hold a lawful group near or at the exit. The
money is posted, so the ledger and the records agree; the quiet game turns the agency and
events off, so a test changes one condition at a time."""

from __future__ import annotations

from dataclasses import replace

from simcore.cases import Case
from simcore.kernel.ledger import (
    LedgerBalances,
    LedgerEntry,
    LedgerLine,
    account_balance,
    apply_entries,
)

from plaza.balance.game import Game
from plaza.sim.agency_state import Enforcement, PlazaCase
from plaza.sim.books import chart
from plaza.sim.books_state import Books, Front
from plaza.sim.data_models import GameData
from plaza.sim.heat_state import Heat
from plaza.sim.legitimacy.actions import ASSETS
from plaza.sim.legitimacy.rules import refreshed
from plaza.sim.legitimacy.state import BuiltLevel, Business, Legitimacy
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import player_person
from tests.support import agency_disabled, events_disabled

HOME = 4
CLEAN_CASH, FRONTS, EQUITY = "C1000_cash", "C1100_fronts", "C3000_leader_equity"
MILLION = 100_000_000  # cents


def quiet(data: GameData) -> GameData:
    return events_disabled(agency_disabled(data))


def with_legitimacy(data: GameData, **changes: object) -> GameData:
    from simcore.data import DataSet

    leg = data.balance.legitimacy.model_copy(update=changes)
    sections = dict(data._set._sections)
    sections["balance"] = data.balance.model_copy(update={"legitimacy": leg})
    return GameData(DataSet(sections))  # type: ignore[arg-type]


def post(game: Game, debit: str, cents: int) -> None:
    """`cents` of `debit` against the leader's lawful equity."""
    entry = LedgerEntry(
        game.state.turn,
        PLAYER_ORG_ID,
        "test",
        (LedgerLine(debit, cents), LedgerLine(EQUITY, -cents)),
        book="clean",
    )
    game.balances = apply_entries(game.balances, (entry,), chart(game.data))


def group_game(
    data: GameData,
    *,
    seed: int = 3,
    clean_months: int | None = None,
    built: int = 4 * MILLION,
    cash: int = MILLION,
    fronts: int = 1,
) -> Game:
    """A game with `fronts` retail businesses in the group, each `clean_months` clean (the years
    the exit asks for, unless given) and
    holding `built` in one seasoned level, and organisation heat at 0."""
    needed = data.balance.legitimacy.clean_months
    clean = needed if clean_months is None else clean_months
    game = Game(data, seed)
    price = data.front_types.types[0].price_cents
    books, group = game.state.sub(Books), Legitimacy(founded_turn=0)
    first = books.next_front_id
    for fid in range(first, first + fronts):
        books = books.put_front(Front(fid, "retail", HOME, 0, price))
        group = group.put(Business(fid, 0, clean_months=clean, levels=(BuiltLevel(-20, built),)))
    game.state = game.state.with_sub(replace(books, next_front_id=first + fronts)).with_sub(group)
    game.state = game.state.with_sub(replace(game.state.sub(Heat), org_bp=0))
    post(game, FRONTS, price * fronts)
    post(game, ASSETS, built * fronts)
    post(game, CLEAN_CASH, cash)
    game.state = refreshed(game.state, data)
    return game


def leader_case(game: Game, *, discovered: bool, case_id: int = 900) -> PlazaCase:
    """An open case on the leader, put in the state."""
    leader = player_person(game.state)
    turn = game.state.turn
    case = Case(
        id=case_id,
        entity_id=PLAYER_ORG_ID,
        kind="person",
        subject_id=leader,
        opened_turn=turn,
        stage_index=0,
        stage_until=turn + 500,
        shown_low_bp=0,
        shown_high_bp=10_000,
        true_odds_bp=5_000,
    )
    pc = PlazaCase(case=case, discovered_turn=game.state.turn if discovered else -1)
    game.state = game.state.with_sub(game.state.sub(Enforcement).put_case(pc))
    return pc


def restoring_entries(data: GameData, balances: LedgerBalances) -> list[LedgerEntry]:
    """One opening entry a book that restores the player's balances, to write a game that kept
    no entries into a save."""
    books = {a.code: a.book for a in data.accounts.accounts}
    lines: dict[str, list[LedgerLine]] = {}
    for (entity, code, _currency), cents in balances.items():
        if entity == PLAYER_ORG_ID and cents:
            lines.setdefault(books[code], []).append(LedgerLine(code, cents))
    return [LedgerEntry(0, PLAYER_ORG_ID, "opening", tuple(x), book=b) for b, x in lines.items()]


def value_of(game: Game, account: str) -> int:
    return account_balance(game.balances, PLAYER_ORG_ID, account)
