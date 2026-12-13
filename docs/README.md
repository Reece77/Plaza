# Plaza documents

The design pack (PL-D0, accepted by Reece 2026-11-26) is the source of truth. Each document was written as a Claude doc and copied here unchanged in PL-M0 sub-task 1 (exported as Markdown on 2026-11-27). `backend/tests/unit/test_design_pack.py` fails if a copied file changes; a change to the pack is made in its Claude doc first and copied again.

| Document | Here | Claude doc | sha256 of the copy |
| --- | --- | --- | --- |
| Roadmap v0.1 | [roadmap.md](roadmap.md) | [Plaza Roadmap v0.1](https://claude.ai/artifact/E8fQoN2YVPr9TZHqky2fQQ) | `dcd0495293b0bb93338480bdfeb7cc592b2391223ada02f3b42cb43ac336dad1` |
| Reuse map v0.1 | [reuse-map.md](reuse-map.md) | [Plaza Reuse Map v0.1](https://claude.ai/artifact/PaqbYADNUKbiuyhpk7D1KN) | `c535e92f211b744b121818ecfad57391f51733692105278ada41839692584c86` |
| ADRs PL-0001 to PL-0011 | [adr/](adr/README.md), one file per ADR | [Plaza ADRs PL-0001 to PL-0008 v0.1](https://claude.ai/artifact/MdRXFLQicghfNuUNrbDvhf) | `96bf1899a3e1e5486f59597ae325f96313e83aa001bcc46fb08b44c9f5b2e21a` (the files rejoined) |
| Game design spec v0.1 | [game-design-spec.md](game-design-spec.md) | [Plaza Game Design Spec v0.1](https://claude.ai/artifact/Ey3m5EEwojkCxcZUgknXXL) | `e19f2b6e28f340c2ab2b7fb3c95069b52bec0c69aa3bbcc8f761349ec1ca2c5c` |
| Open questions v0.1 | [questions.md](questions.md) | [Plaza Open Questions v0.1](https://claude.ai/artifact/37aheq5Nfp8nSmR1LASQqg) | `8ec2130f5ab270bddf42aaf0965afebf564d8041066e70f65d3e38a484b4a651` |
| Research dossier v1 | [research/dossier-v1.md](research/dossier-v1.md) | [Plaza Research Dossier v1 (2006–2016)](https://claude.ai/artifact/GLeFCi6fwibpCDTvk6yuMK) | `3e377005f4ffe13300ca36c10e54fd9e65196b500a9ad45295de1314cec0767b` |
| Research dossier v2 | [research/dossier-v2.md](research/dossier-v2.md) | [Plaza Research Dossier v2 (2016–2025)](https://claude.ai/artifact/3hwtYj5yNwJJexSVeQjwHt) | `ee51178f11d8af11fdffad831f59ade4bf09a163d4c95f9e34d761a5f738b0b1` |
| Concept and new-project prompt | not copied (superseded by the pack) | [Plaza: Cartel Management Game](https://claude.ai/artifact/QZM26BspysoM2TWQD7RiXD) | — |

Amended at PL-M1a (Reece, 2026-11-30): spec section 5.1 and ADR PL-0009, copied again with their new sha256s above. Amended at PL-M3a (Reece, 2026-12-01): ADR PL-0002 section 5 (the territory phase), PL-0003 section 6 (plaza upkeep and patronage), PL-0009 row 33's key, and spec sections 4.1 and 9 (the territory phase and an amendment note), copied at PL-M3a's merge with the new sha256s above. Amended at PL-M7c (Reece, 2026-12-08): the roadmap (PL-M7c's row, decision 3's amendment and the milestone statuses to PL-M7a) and spec section 6.1 (heroin and cocaine), copied at PL-M7c's merge; the spec copy also gains section 5.1's PL-M1a amendment note, which the Claude doc carried and the earlier copy did not. The dossier gains section 6 (heroin and cocaine) from PL-M7c's brief, Appendix A (question 1); the dossier's Claude doc does not carry it yet. New sha256s above. Amended 2026-12-13 (Reece's browser research): dossier v2 gains CBP seizures FY2021–FY2025, NSDUH 2016–2024, the DEA's 2019, 2024 and 2025 assessments and the EUDA's own cocaine figures, made in its Claude doc and copied again; new sha256 above.

Practice saves for playtests (PL-M5c, PL-M9a): [playtest.md](playtest.md). Milestone briefs live in [tasks/](tasks/README.md); each is copied from its Claude doc when its session starts and gains a "Decisions made" section as the session works. Column reference for the save schema: [data-dictionary.md](data-dictionary.md).

Precedence (CLAUDE.md section 1): on technical matters sim-core's ADRs and Plaza's ADRs override the spec; any other conflict is a question for Reece.
