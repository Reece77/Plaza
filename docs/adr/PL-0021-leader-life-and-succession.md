# PL-0021: the leader's life, family, heirs and dynasty (PL-M18)

- Status: **Accepted** (Reece, 2026-12-20, PL-M18 brief, all twelve defaults). Not part of the v1 pack: the pack's ADRs PL-0001 to PL-0011 are copied files and are not edited (`test_design_pack.py`), so this record names what it amends. Model: PT `ptk/sim/founder/` and `ptk/sim/family/` (`@0bf57f6`); TST `docs/formulas.md` §32, §45 and §52.

## 1. Where it lives

sim-core v1.0.0 has no founder, family or dynasty modules: the lift moved from 0.5 to 0.6 to 0.7 and then to "the next minor with Plaza's PL-M17/M18 as second caller" (SC-0019 to SC-0021), and no release holds it. PL-M18 builds them on v1.0.0, as PL-0017 did for automation, in two self-contained packages, `plaza.sim.leader` and `plaza.sim.family`, with port headers. They use sim-core's `Person.strain` and burnout thresholds, `simcore.governance` succession, the calendar's late turns (TST ADR-0024) and the ledger. The generic parts (traits, the bond rule, mortality, the estate's order) carry no game nouns, so that a sim-core session can lift them with PT and Plaza as callers. No sim-core upgrade.

## 2. Streams (amends PL-0009, append-only)

| id | name | key | draws |
| --- | --- | --- | --- |
| 50 | `leader_life` | `(person_id, 0, year)` | death of age, each January |
| 50 | `leader_life` | `(person_id, 1, turn)` | death at very high personal heat, after a warning |
| 51 | `family` | `(head_id, 0, turn)` | the family's month: a partner arriving, a birth, rival pressure, the agency's trace |
| 51 | `family` | `(head_id, 1, index)` | an heir's record, generated in the month they come of age |
| 51 | `family` | `(head_id, 2, 0)` | the family at New game: the partner's age, children and their birth months |

Each name has one call site (TST ADR-0013): `plaza.sim.leader.mortality.life_draw` and `plaza.sim.family.month.family_draw`; the second key element tells the draws apart. Dynasty mode needs no draw of its own (succession is sim-core's deterministic `succeed`), so the brief's proposed row 52 `dynasty` is not taken.

Three lanes (PL-M11, PL-M16, PL-M18) ran at once. PL-M18 took 50-52 from a lane-C block 50-59 and left 43-49 to the other lanes, so that no two lanes take the same id. PL-0009 is a hashed pack file, so the rows are recorded here.

## 3. Persona

Four public traits, 0-100: **Feared**, **Respected**, **Reckless** and **Discreet** (TST's Ruthless, Beloved and Reckless, with Discreet in place of Visionary). Each starts at 20 and drifts 2 points a month back toward it; at New game the player may lean one trait to 40. Sources are the player's own choices and the organisation's outcomes (`plaza/data/leader.yaml`), each with points and a yearly cap. Effects apply at 60 and above. They are applied by the leader phase as nudges on shown quantities (holders' confidence, plaza control, the leader's own heat), never by editing another system's formula. A top trait shows in words once it leads the next by 5. Traits and their causes are public.

## 4. Stress, burnout and energy

- **Stress** is the leader's sim-core strain. The leader phase adds the leader's own sources after sim-core's step: energy used above the comfort share, personal heat above raised (per band), an open case against the leader past investigation, an active war, the holders' weight-averaged confidence below the low line, critical events answered. Reliefs: family time, lifestyle, and a month's rest. Each month's parts are kept for Explain.
- **Burnout** keeps sim-core's thresholds (80 in, 40 out). While burnt out, the leader's energy falls by `leader.energy.burnout_cut_bp` and their personal work share is scaled by `leader.burnout_share_bp`, in `custody.leader_share`'s pattern.
- **The burnout choice** is shown state with player actions, not an event of PL-M8's director: rest a month, push on (stress +5, Reckless +4), or hand more to owners (no effect beyond the link). This keeps the director's caps and draws, and every v1 events target, untouched. An unanswered burnout is "hand more to owners".
- **Energy** is Plaza's own record: 60 a month, reset each month. It is spent only on personal attention: lobbying sit-downs, family time (0-20), bringing an heir in, going to ground. sim-core hiring's founder energy is not used, so no v1 action is refused for energy.

## 5. The leader's clean wealth (amends PL-0003)

The leader's account (`C1300_leader_account`) and `pay_leader`/`pay_back` are unchanged. **Lifestyle** (modest, comfortable, lavish; default comfortable at no cost) and **protection** (none, some, full; default none) are monthly costs from the account, debiting `C5600_leader_lifestyle` and `C5610_family_protection`. A cost the account cannot meet steps the level down and is logged; the account never goes negative. A partner who leaves takes `family.separation.share_bp` of the account (`C5620_separation`). An estate that leaves the game debits `C3100_estate_out` (equity). Every PL-M18 entry is in the clean book; none touches the dirty book. The agency's trace of family accounts seizes a share of the account through PL-M4's seizure hook (`C5500_losses`, with a court record).

## 6. The family and the content rules (PL-0008; pack question 6)

- **Setting at New game:** none (the default: no records, no draws, no writes), partner, or partner and children. Family members are generated, never real.
- **Life:** a partner may arrive, children may be born; minors are **engine records only** (birth month and a hidden record made at coming of age). No view, API field, screen, event, inbox line, prompt or draft names, counts or mentions a minor.
- **The bond:** relationship 0-100 moves with family time, falls in a burnout month and under pressure; below the separation line for six months the partner leaves, as an outcome line.
- **Pressure points:** rivals in a war against the organisation, and the agency while a case against the leader is past investigation. Protection halves both. **Pressure is reported only as its effect** on the leader and the organisation (stress, the relationship, money spent, a seized share, a holder's confidence). No family member is ever shown harmed, threatened by name, taken or arrested. Pressure never refers to children at any age.
- **Guard:** `tools/content_rules/terms.yaml` gains rules for family nouns near harm, threat or abduction words, and for words for minors in family and event data; the LLM validator rejects drafts that pair a family member with such a word.

## 7. Heirs, the estate and succession (amends PL-0007 §5)

- A child appears in the month they reach `family.adult_age` (21) as an **adult heir**, a sim-core `Person` with revealed ranges and hidden potential, held by the family record until brought in (`bring_in_heir`), when they join the members at the entry rank and are paid, grown and revealed like any member. Not brought in within `family.heir.own_way_months`, they go their own way.
- **Candidates** in the council's succession: the seated holders, as at PL-M6, plus every adult heir who is an active member at `council.holder_min_rank` or above. An heir's rating adds `family.heir.bonus` × the late leader's standing ((weight-averaged confidence − 50) / 50). The council still chooses with `simcore.governance.succeed`; no candidate is PL-M6's `no_successor` game over.
- If an heir succeeds, the family continues under them and their persona starts at `start + inherit_share × (parent − start)`; otherwise the family leaves play with the late leader.
- **The estate:** on death, the account passes to an heir successor and otherwise leaves the game. On capture it stays the captured leader's, as before.

## 8. Death (PL-0011 question 9)

- **Of age:** each January from 70, the life-table chance × 0.7, scaled by stress (0.85-1.25) and by family time (down to 0.9), drawn on `leader_life` `(person_id, year)`.
- **At very high personal heat:** while personal heat is in the top band and the organisation is in a war, the leader is **warned** first (shown state; the player may go to ground, raise protection or carry on). Only from the second consecutive warning month, and only if the player carried on, may the leader die, on `leader_life` `(person_id, turn)`.
- Chances and draws are hidden; the warning is shown. Death is one outcome line with a cause category and calls `council.leader_lost(..., "death")`.

## 9. Dynasty mode (TST ADR-0024)

At the end of December 2035 a standard save is complete, as in v1 (`campaign_complete`). The player may then **continue as a dynasty** to December 2065 (720 turns), or end; dynasty length may also be chosen at New game or before the end. Every rule past 2035 is gated on the year, not the mode, so nothing before January 2036 depends on it. PL-M13's cycles and the price walk continue on their own streams and keys. A `generations` record is written at each change of leader. The length is kept in the `leader` record; `SaveInfo.campaign_turns` carries the campaign's last turn, as before.

## 10. The owner's temper (amends PL-0017)

See PL-0017's amendment section: each owner is steady (PL-M17's rule) or cautious (holds production back while the organisation's heat band is raised or worse).

**Consequences.**
- The leader is a person whose life the player manages, and the council's succession has its second caller.
- v1 readings may move, because stress, persona and death act in every game; every v1 target keeps its verdict (PL-M18 sub-task 17, "Moved at PL-M18").
- Plaza now holds its own founder and family code beside PT's and TST's. A sim-core lift is a follow-up.
