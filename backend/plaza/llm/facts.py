"""The prompt facts a text may take about a member (SC-0008; spec 16).

A prompt reads a member only through `member_facts`, which takes the organisation's public
view (`plaza.sim.member_views`), never a `Person`: informant risk, potential and the other
hidden values cannot reach a prompt. No text kind uses it yet (PL-M8).
"""

from __future__ import annotations

from simcore_llm.prompts import PublicFacts

from plaza.sim.member_views import MemberSummaryView


def member_facts(member: MemberSummaryView, facts: PublicFacts | None = None) -> PublicFacts:
    out = PublicFacts() if facts is None else facts
    return (
        out.add("member_name", f"{member.first_name} {member.last_name}".strip())
        .add("member_role", member.role_label)
        .add("member_rank", member.rank_label)
        .add("member_age", member.age)
    )
