"""PL-M4: the books API. Both books, fronts, financiers and loans through the actions
endpoint, Explain on every number summing to the value shown, refusals as HTTP errors with
their codes, the Overview and map fields, a save closed and reopened, and no financier
patience in any response."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.db import saves
from plaza.sim.books_state import Books
from plaza.sim.data_models import GameData
from tests.integration.test_api_people import HIDDEN_WORDS

NEW = {
    "slug": "bk",
    "org_name": "Org",
    "leader_name": "Ana Reyes",
    "background": "accountant",
    "seed": 11,
}
HOME = 4


def _act(client: TestClient, body: dict[str, object]) -> dict[str, object]:
    out = client.post("/api/saves/bk/actions", json=body)
    assert out.status_code == 200, out.text
    return out.json()  # type: ignore[no-any-return]


def _refused(client: TestClient, body: dict[str, object], status: int, code: str) -> None:
    out = client.post("/api/saves/bk/actions", json=body)
    assert out.status_code == status, out.text
    assert out.json()["code"] == code


def test_books_through_the_api(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    assert client.post("/api/saves", json=NEW).status_code == 200
    books = client.get("/api/saves/bk/books").json()
    assert {a["code"] for a in books["dirty"]["accounts"]} | {
        a["code"] for a in books["clean"]["accounts"]
    } == {a.code for a in data.accounts.accounts}
    (front,) = books["fronts"]
    assert front["type"] == "retail" and front["plaza_id"] == HOME and not front["worked"]
    assert len(books["financiers"]) == 4 and len(books["front_types"]) == 5

    _act(client, {"kind": "set_laundering", "front_id": 1, "amount_cents": 300_000})
    said = _act(client, {"kind": "borrow", "financier_id": 1, "amount_cents": 1_000_000})
    assert said["messages"] and "advanced a loan" in said["messages"][0]
    _refused(
        client, {"kind": "set_laundering", "front_id": 9, "amount_cents": 0}, 404, "front_not_found"
    )
    _refused(client, {"kind": "borrow", "financier_id": 1, "amount_cents": 0}, 400, "books_rule")
    _refused(client, {"kind": "repay", "loan_id": 7, "amount_cents": 1}, 404, "loan_not_found")
    _refused(
        client, {"kind": "buy_front", "front_type": "retail", "plaza_id": 1}, 400, "books_rule"
    )

    state = client.post("/api/saves/bk/advance").json()
    assert state["laundered_cents"] == 300_000 and state["debt_cents"] > 0
    books = client.get("/api/saves/bk/books").json()
    (front,) = books["fronts"]
    assert front["worked"] and front["taken_cents"] == 300_000
    assert books["laundered_cents"] == 300_000

    e = client.get("/api/saves/bk/books/fronts/1/explain/laundering").json()
    assert e["total"] == front["arrived_cents"]
    lines = [x["value"] for x in e["lines"]]
    assert e["total"] == lines[0] - sum(lines[1:])
    x = client.get("/api/saves/bk/books/fronts/1/explain/exposure").json()
    assert x["total"] == front["exposure_bp"] == sum(v["value"] for v in x["lines"])
    i = client.get("/api/saves/bk/books/loans/1/explain").json()
    assert i["total"] == sum(v["value"] for v in i["lines"])
    owed = client.get("/api/saves/bk/books/pay-owed/explain").json()
    assert owed["total"] == books["pay_owed_cents"]
    for book in ("dirty", "clean"):
        for account in books[book]["accounts"]:
            got = client.get(f"/api/saves/bk/books/explain/account/{account['code']}").json()
            assert got["total_cents"] == account["balance_cents"], account["code"]
            assert sum(ln["amount_cents"] for ln in got["lines"]) == got["total_cents"]
    assert client.get("/api/saves/bk/books/explain/account/X9").status_code == 404
    assert client.get("/api/saves/bk/books/fronts/9/explain/laundering").status_code == 404

    clean = books["clean"]["cash_cents"]
    _act(client, {"kind": "pay_leader", "amount_cents": clean})
    assert client.get("/api/saves/bk/books").json()["leader_account_cents"] == clean
    plaza = next(p for p in client.get("/api/saves/bk/map").json()["plazas"] if p["id"] == HOME)
    assert plaza["fronts"] == ["Retail 1"]

    # Closed and reopened: the books read back the same.
    before = client.get("/api/saves/bk/books").json()
    again = TestClient(create_app())
    assert again.get("/api/saves/bk/books").json() == before


def test_no_financier_patience_in_any_response(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    client.post("/api/saves", json=NEW)
    _act(client, {"kind": "borrow", "financier_id": 2, "amount_cents": 1_000_000})
    for _ in range(3):
        client.post("/api/saves/bk/advance")
    parts = [
        client.get("/openapi.json").text,
        client.get("/api/saves/bk/books").text,
        client.get("/api/saves/bk/books/fronts/1/explain/laundering").text,
        client.get("/api/saves/bk/books/fronts/1/explain/exposure").text,
        client.get("/api/saves/bk/books/loans/1/explain").text,
        client.get("/api/saves/bk/books/pay-owed/explain").text,
        client.get("/api/saves/bk/books/explain/account/D2100_financier_loans").text,
        client.get("/api/saves/bk/state").text,
        client.get("/api/saves/bk/map").text,
    ]
    lowered = "\n".join(parts).lower()
    for word in (*HIDDEN_WORDS, "patien"):
        assert word not in lowered, word
    state, _ = saves.read_state(saves.open_save(save_dir, "bk"))
    assert state.sub(Books).financiers
