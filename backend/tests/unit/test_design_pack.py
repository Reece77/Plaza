"""The design pack is copied into docs/ unchanged (PL-M0 sub-task 1; docs/README.md). A
change to a copied file fails here: change the Claude doc first, copy it again and update
the hash with the reason in CHANGELOG.md."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

DOCS = Path(__file__).resolve().parents[3] / "docs"
PACK = {
    "roadmap.md": "dcd0495293b0bb93338480bdfeb7cc592b2391223ada02f3b42cb43ac336dad1",
    "reuse-map.md": "c535e92f211b744b121818ecfad57391f51733692105278ada41839692584c86",
    "game-design-spec.md": "e19f2b6e28f340c2ab2b7fb3c95069b52bec0c69aa3bbcc8f761349ec1ca2c5c",
    "questions.md": "8ec2130f5ab270bddf42aaf0965afebf564d8041066e70f65d3e38a484b4a651",
    "research/dossier-v1.md": "3e377005f4ffe13300ca36c10e54fd9e65196b500a9ad45295de1314cec0767b",
    "research/dossier-v2.md": "ee51178f11d8af11fdffad831f59ade4bf09a163d4c95f9e34d761a5f738b0b1",
    "v2-design-pack.md": "cd1f632ad3dd3e18eb49e9ef64cc98fcffb72407ac1ba12191879a2db4fa85f7",
}
ADR_PACK = "96bf1899a3e1e5486f59597ae325f96313e83aa001bcc46fb08b44c9f5b2e21a"
ADR_ORDER = ("0001", "0002", "0003", "0004", "0005", "0006", "0007", "0008", "0011", "0009", "0010")
PREAMBLE = "## The pack's preamble (verbatim)\n\n"
CLOSING = "## The pack's closing section (verbatim)\n\n"


@pytest.mark.parametrize("name", sorted(PACK))
def test_copied_document_unchanged(name: str) -> None:
    digest = hashlib.sha256((DOCS / name).read_bytes()).hexdigest()
    assert digest == PACK[name], f"docs/{name} differs from the design pack's copy"


def test_adr_files_rejoin_to_the_pack_document() -> None:
    readme = (DOCS / "adr" / "README.md").read_text(encoding="utf-8")
    head = readme.split(PREAMBLE, 1)[1].split(CLOSING, 1)[0]
    tail = readme.split(CLOSING, 1)[1]
    adrs = DOCS / "adr"
    body = "".join(next(adrs.glob(f"PL-{n}-*.md")).read_text(encoding="utf-8") for n in ADR_ORDER)
    assert hashlib.sha256((head + body + tail).encode()).hexdigest() == ADR_PACK
