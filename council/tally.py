"""内置计票策略。Phase 2 起由 policy-pack 插件注册；内核仍负责法定人数与落事件。"""

from __future__ import annotations

import math

from .contracts import TallyContext, TallyResult
from .meeting_schema import VoteRecord
from .parliament_schema import VoteRule


class DefaultTallyPolicy:
    name = "default"

    def tally(self, vote: VoteRecord, rule: VoteRule, context: TallyContext) -> TallyResult:
        choices = vote.choices
        yes = sum(1 for choice in choices.values() if choice == "aye")
        no = sum(1 for choice in choices.values() if choice == "nay")
        abstain = sum(1 for choice in choices.values() if choice == "abstain")

        if rule.veto and rule.veto.enabled and vote.kind == "substantive":
            holders = set(rule.veto.holders)
            vetoers = [
                participant_id
                for participant_id, role_id in context.voting_participants
                if role_id in holders and choices.get(participant_id) == "nay"
            ]
            if vetoers:
                return TallyResult(
                    yes=yes,
                    no=no,
                    abstain=abstain,
                    passed=False,
                    vetoed=True,
                    veto_holders=vetoers,
                    note="常任成员否决",
                )

        denominator = context.expected_seats if rule.denominator == "all_seats" else yes + no
        if rule.threshold == "simple_majority":
            passed = yes > no
        elif rule.threshold == "two_thirds":
            passed = (yes + no) > 0 and yes >= math.ceil((yes + no) * 2 / 3)
        elif rule.threshold == "consensus":
            passed = no == 0 and yes > 0
        elif rule.threshold == "custom":
            passed = denominator > 0 and (yes / denominator) >= (rule.value or 0.0)
        else:
            raise ValueError(f"未知表决规则: {rule.threshold}")

        note = ""
        if yes == no and yes + no > 0:
            passed = False
            note = "平票，按规则视为未通过"
        elif not passed:
            note = "未达门槛"
        return TallyResult(yes=yes, no=no, abstain=abstain, passed=passed, note=note)
