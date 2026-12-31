"""最小会议引擎：状态机、动议、修正案、表决与用户批准。

当前版本聚焦 minimal 议会的 dry run；un_like 的否决/跨厅流程在后续扩展。
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any

from .contracts import TallyContext, TallyPolicy
from .meeting_schema import (
    Amendment,
    Draft,
    MeetingEvent,
    MeetingResult,
    MeetingScenario,
    MeetingState,
    Motion,
    Participant,
    ScenarioAction,
    UserDecision,
    VoteRecord,
)
from .parliament_modules import MOTION_MODULES
from .parliament_schema import ChamberConfig, ParliamentConfig, RoleConfig, StageConfig, TrackConfig, VoteRule
from .tally import DefaultTallyPolicy


class MeetingError(ValueError):
    """非法会议动作或状态。"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def apply_user_decision(state: MeetingState, decision: str, reason: str = "") -> MeetingState:
    """对已进入 awaiting_user 的会议应用用户决定；供 CLI 恢复状态后使用。"""
    if state.phase != "awaiting_user":
        raise MeetingError(f"当前 phase={state.phase}，不在等待用户批准")
    if decision not in {"approve", "reject", "return"}:
        raise MeetingError("decision 必须是 approve/reject/return")
    if state.result is None:
        raise MeetingError("会议没有结果，无法应用用户决定")
    user_decision = UserDecision(decision=decision, reason=reason.strip(), at=_now())
    state.user_decision = user_decision
    state.result.outcome = {"approve": "adopted", "reject": "rejected", "return": "returned"}[decision]
    state.phase = "completed"
    state.events.append(
        MeetingEvent(
            seq=state.next_seq(),
            type="user_decision",
            payload=user_decision.model_dump(),
            created_at=_now(),
        )
    )
    state.updated_at = _now()
    return state


class MeetingEngine:
    def __init__(
        self,
        scenario: MeetingScenario,
        parliament: ParliamentConfig,
        tally_policy: TallyPolicy | None = None,
    ) -> None:
        self.scenario = scenario
        self.parliament = parliament
        self.tally_policy = tally_policy or DefaultTallyPolicy()
        self.chamber = parliament.chamber(scenario.chamber_id)
        if self.chamber is None:
            raise MeetingError(f"未知议事厅: {scenario.chamber_id}；可用: {[c.id for c in parliament.chambers]}")
        if not self.chamber.stages:
            raise MeetingError(f"议事厅 {self.chamber.id} 没有阶段")

        agenda_type = scenario.agenda[0].kind if scenario.agenda else "decision"
        self.track = self._resolve_track(scenario.track_id, agenda_type)
        self.participants = list(scenario.participants)
        if not self.participants:
            raise MeetingError("会议没有参与者")
        self._role_cache: dict[str, RoleConfig] = {role.id: role for role in self.chamber.roles}
        for participant in self.participants:
            if participant.role_id not in self._role_cache:
                raise MeetingError(
                    f"参与者 {participant.id} 的角色 {participant.role_id} 不在议事厅角色表中"
                )
        self.voting_participants = [participant for participant in self.participants if self.is_voting(participant)]
        if not self.voting_participants:
            raise MeetingError("会议没有有表决权的参与者")

        self.state = MeetingState(
            session_id=scenario.session_id,
            parliament=parliament,
            chamber_id=self.chamber.id,
            track_id=self.track.id,
            topic=scenario.topic,
            background=scenario.background,
            participants=self.participants,
            agenda=scenario.agenda,
            draft=scenario.draft.model_copy(deep=True),
            stage_index=0,
            stage_id=self.chamber.stages[0].id,
            phase="in_session",
            created_at=_now(),
            updated_at=_now(),
        )
        self._open_votes: dict[tuple[str, str], VoteRecord] = {}
        self._motion_counter = 0
        self._amendment_counter = 0
        self._vote_counter = 0
        self._emit("session_started", payload={"topic": scenario.topic, "track": self.track.id})

    @classmethod
    def from_state(
        cls,
        state: MeetingState,
        parliament: ParliamentConfig,
        tally_policy: TallyPolicy | None = None,
    ) -> "MeetingEngine":
        """从持久化状态恢复引擎，用于 meeting act 的逐步推进。"""
        engine = cls.__new__(cls)
        engine.scenario = None
        engine.parliament = parliament
        engine.tally_policy = tally_policy or DefaultTallyPolicy()
        engine.chamber = parliament.chamber(state.chamber_id)
        if engine.chamber is None:
            raise MeetingError(f"状态引用了不存在的议事厅: {state.chamber_id}")
        engine.track = next((track for track in parliament.tracks if track.id == state.track_id), None)
        if engine.track is None:
            raise MeetingError(f"状态引用了不存在的轨道: {state.track_id}")
        engine.participants = list(state.participants)
        engine._role_cache = {role.id: role for role in engine.chamber.roles}
        for participant in engine.participants:
            if participant.role_id not in engine._role_cache:
                raise MeetingError(f"参与者 {participant.id} 的角色 {participant.role_id} 不在议事厅角色表中")
        engine.voting_participants = [p for p in engine.participants if engine.is_voting(p)]
        if not engine.voting_participants:
            raise MeetingError("状态中没有有表决权的参与者")
        engine.state = state
        engine._open_votes = {
            (vote.target_type, vote.target_id): vote for vote in state.votes if not vote.closed
        }
        engine._motion_counter = len(state.motions)
        engine._amendment_counter = len(state.amendments)
        engine._vote_counter = len(state.votes)
        return engine

    # -- 基础属性 -----------------------------------------------------

    def _resolve_track(self, track_id: str | None, agenda_type: str) -> TrackConfig:
        if track_id:
            for track in self.parliament.tracks:
                if track.id == track_id:
                    return track
            raise MeetingError(f"未知轨道: {track_id}")
        track = self.parliament.track_for(agenda_type)
        if track is None:
            if not self.parliament.tracks:
                raise MeetingError("议会没有轨道")
            track = self.parliament.tracks[0]
        return track

    @property
    def stage(self) -> StageConfig:
        return self.chamber.stages[self.state.stage_index]

    def role_of(self, participant: Participant) -> RoleConfig:
        return self._role_cache[participant.role_id]

    def is_voting(self, participant: Participant) -> bool:
        if participant.voting is not None:
            return participant.voting
        return self.role_of(participant).voting

    def is_neutral(self, participant: Participant) -> bool:
        if participant.neutrality is not None:
            return participant.neutrality
        return self.role_of(participant).neutrality

    def expected_seats(self) -> int:
        if self.chamber.seats.total is not None:
            return self.chamber.seats.total
        return len(self.voting_participants)

    def quorum_required(self) -> int:
        return max(1, math.ceil(self.chamber.quorum * self.expected_seats()))

    def requires_user_approval(self) -> bool:
        return bool(self.track.user_approval or self.parliament.user_authority.final_approval)

    # -- 事件 ---------------------------------------------------------

    def _emit(self, event_type: str, actor_id: str | None = None, payload: dict[str, Any] | None = None) -> None:
        self.state.events.append(
            MeetingEvent(
                seq=self.state.next_seq(),
                type=event_type,
                actor_id=actor_id,
                payload=payload or {},
                created_at=_now(),
            )
        )
        self.state.updated_at = _now()

    # -- 运行 ---------------------------------------------------------

    def run(self) -> MeetingState:
        try:
            for action in self.scenario.script:
                self.execute(action)
        except MeetingError:
            self.state.phase = "failed"
            self._emit("session_failed", payload={"reason": "见上一条动作错误"})
            raise
        return self.state

    def execute(self, action: ScenarioAction) -> None:
        if self.state.phase == "failed":
            raise MeetingError("会议已失败，不能继续")
        if action.action == "open":
            self.open_session()
        elif action.action == "adopt_agenda":
            self.adopt_agenda()
        elif action.action == "speak":
            self.speak(action)
        elif action.action == "amend":
            self.propose_amendment(action)
        elif action.action == "move":
            self.move(action)
        elif action.action == "vote":
            self.cast_vote(action)
        elif action.action == "close_vote":
            self.close_vote(action)
        elif action.action == "user_decision":
            self.user_decision(action)
        elif action.action == "archive":
            self.archive()
        else:
            raise MeetingError(f"未知动作: {action.action}")

    # -- 会议动作 -----------------------------------------------------

    def open_session(self) -> None:
        if self.stage.id != "call_to_order":
            raise MeetingError(f"当前阶段 {self.stage.id} 不能执行 open")
        if len(self.voting_participants) < self.quorum_required():
            raise MeetingError(
                f"未达法定人数：需要 {self.quorum_required()} 名有表决权参与者，"
                f"实际 {len(self.voting_participants)} 名"
            )
        self._emit("opened", payload={"quorum_required": self.quorum_required()})
        self.advance("agenda")

    def adopt_agenda(self) -> None:
        if self.stage.id != "agenda":
            raise MeetingError(f"当前阶段 {self.stage.id} 不能执行 adopt_agenda")
        self._emit("agenda_adopted", payload={"items": [item.title for item in self.state.agenda]})
        self.advance()

    def speak(self, action: ScenarioAction) -> None:
        if self.stage.kind not in {"debate", "review", "committee"}:
            raise MeetingError(f"当前阶段 {self.stage.id} 不允许发言")
        actor = self._actor(action.actor)
        if not action.text.strip():
            raise MeetingError("发言内容不能为空")
        self._emit("speech", actor_id=actor.id, payload={"text": action.text.strip(), "stage": self.stage.id})

    def propose_amendment(self, action: ScenarioAction) -> None:
        if self.stage.id not in {"plenary_debate", "committee_drafting"}:
            raise MeetingError(f"当前阶段 {self.stage.id} 不允许提出修正案")
        actor = self._actor(action.actor)
        if action.clause_index is None:
            raise MeetingError("amend 需要 clause_index")
        if not action.text.strip():
            raise MeetingError("修正内容不能为空")
        if action.clause_index < 0 or action.clause_index >= len(self.state.draft.clauses):
            raise MeetingError(f"clause_index {action.clause_index} 越界")
        self._amendment_counter += 1
        amendment = Amendment(
            id=f"amendment_{self._amendment_counter}",
            target_id=self.state.draft.id,
            base_version=self.state.draft.version,
            clause_index=action.clause_index,
            operation="replace",
            text=action.text.strip(),
            reason=action.reason.strip(),
            author_id=actor.id,
        )
        self.state.amendments.append(amendment)
        self._emit("amendment_proposed", actor_id=actor.id, payload=amendment.model_dump())

    def move(self, action: ScenarioAction) -> None:
        if not action.motion:
            raise MeetingError("move 需要 motion")
        actor = self._actor(action.actor)
        if action.motion not in {motion.id for motion in self.chamber.motions}:
            raise MeetingError(f"议事厅 {self.chamber.id} 不支持动议 {action.motion}")
        if action.motion not in self.stage.allowed_motions:
            raise MeetingError(f"阶段 {self.stage.id} 不允许动议 {action.motion}")
        if action.motion not in MOTION_MODULES:
            raise MeetingError(f"未注册动议: {action.motion}")
        self._motion_counter += 1
        motion = Motion(
            id=f"motion_{self._motion_counter}",
            type=action.motion,
            actor_id=actor.id,
            target_id=action.target_id,
            text=action.text.strip(),
        )
        self.state.motions.append(motion)
        self._emit("motion_moved", actor_id=actor.id, payload=motion.model_dump())

    def cast_vote(self, action: ScenarioAction) -> None:
        actor = self._actor(action.actor)
        if not self.is_voting(actor):
            raise MeetingError(f"{actor.name} 没有表决权")
        target_type, target_id = self._resolve_target(action)
        if action.choice not in {"aye", "nay", "abstain"}:
            raise MeetingError("vote 需要 choice=aye/nay/abstain")
        key = (target_type, target_id)
        vote = self._open_votes.get(key)
        if vote is None:
            rule = self._rule_for(target_type, self._motion_for(target_id) if target_type == "motion" else None)
            self._vote_counter += 1
            vote = VoteRecord(
                id=f"vote_{self._vote_counter}",
                target_type=target_type,
                target_id=target_id,
                target_version=self.state.draft.version if target_type in {"draft", "amendment"} else None,
                target_hash=self.state.draft.version_hash() if target_type in {"draft", "amendment"} else "",
                kind="procedural" if target_type == "motion" and self._motion_for(target_id) and self._motion_for(target_id).type in {"close_debate", "suspend_meeting", "adjourn_meeting", "adjourn_debate"} else "substantive",
                rule=rule.threshold,
                denominator=rule.denominator,
                quorum_required=self.quorum_required(),
            )
            self._open_votes[key] = vote
            self.state.votes.append(vote)
        if actor.id in vote.choices:
            raise MeetingError(f"{actor.name} 已经投过票")
        vote.choices[actor.id] = action.choice
        self._emit("vote_cast", actor_id=actor.id, payload={"target_type": target_type, "target_id": target_id, "choice": action.choice})

    def close_vote(self, action: ScenarioAction) -> None:
        target_type, target_id = self._resolve_target(action)
        key = (target_type, target_id)
        vote = self._open_votes.pop(key, None)
        if vote is None:
            raise MeetingError(f"没有进行中的表决: {target_type}/{target_id}")
        rule = self._rule_for(target_type, self._motion_for(target_id) if target_type == "motion" else None)
        self._tally(vote, rule)
        vote.closed = True
        self._emit("vote_closed", payload=vote.model_dump())
        self._apply_vote(vote)

    def user_decision(self, action: ScenarioAction) -> None:
        if self.state.phase != "awaiting_user":
            raise MeetingError("当前不在等待用户批准阶段")
        if action.decision not in {"approve", "reject", "return"}:
            raise MeetingError("user_decision 需要 approve/reject/return")
        decision = UserDecision(decision=action.decision, reason=action.reason.strip(), at=_now())
        self.state.user_decision = decision
        assert self.state.result is not None
        self.state.result.outcome = {
            "approve": "adopted",
            "reject": "rejected",
            "return": "returned",
        }[decision.decision]
        self.state.phase = "completed"
        self._emit("user_decision", payload=decision.model_dump())

    def archive(self) -> None:
        if self.stage.id != "archive":
            try:
                self.advance("archive")
            except MeetingError:
                pass
        self._emit("archived", payload={"outcome": self.state.result.outcome if self.state.result else "none"})
        if self.state.phase == "in_session" and self.state.result is None:
            raise MeetingError("会议尚无结果，不能归档")
        self.state.phase = "completed"

    # -- 表决与结果 ---------------------------------------------------

    def _tally(self, vote: VoteRecord, rule: VoteRule) -> None:
        choices = vote.choices
        yes = sum(1 for choice in choices.values() if choice == "aye")
        no = sum(1 for choice in choices.values() if choice == "nay")
        abstain = sum(1 for choice in choices.values() if choice == "abstain")
        vote.yes, vote.no, vote.abstain = yes, no, abstain
        vote.quorum_met = len(choices) >= vote.quorum_required
        if not vote.quorum_met:
            vote.passed = False
            vote.note = "未达法定人数"
            raise MeetingError(
                f"表决未达法定人数：需要 {vote.quorum_required()} 票，实际 {len(choices)} 票"
            )

        motion = None
        if vote.target_type == "motion":
            motion = next((item for item in self.state.motions if item.id == vote.target_id), None)
        context = TallyContext(
            chamber_id=self.chamber.id,
            motion_type=motion.type if motion else None,
            target_type=vote.target_type,
            target_id=vote.target_id,
            expected_seats=self.expected_seats(),
            voting_participants=[
                (participant.id, participant.role_id) for participant in self.voting_participants
            ],
        )
        try:
            result = self.tally_policy.tally(vote, rule, context)
        except ValueError as exc:
            raise MeetingError(str(exc)) from exc
        vote.yes, vote.no, vote.abstain = result.yes, result.no, result.abstain
        vote.passed = result.passed
        vote.vetoed = result.vetoed
        vote.veto_holders = list(result.veto_holders)
        vote.note = result.note

    def _apply_vote(self, vote: VoteRecord) -> None:
        if vote.target_type == "motion":
            motion = self._motion_for(vote.target_id)
            if motion is None:
                raise MeetingError(f"未知动议: {vote.target_id}")
            motion.status = "adopted" if vote.passed else "rejected"
            if vote.passed:
                self._apply_motion(motion)
            return

        if vote.target_type == "amendment":
            amendment = self._amendment_for(vote.target_id)
            if amendment is None:
                raise MeetingError(f"未知修正案: {vote.target_id}")
            amendment.status = "adopted" if vote.passed else "rejected"
            if vote.passed:
                self._apply_amendment(amendment)
            if all(item.status != "proposed" for item in self.state.amendments):
                if self.stage.id == "amendment_vote":
                    self.advance("final_vote")
            return

        if vote.target_type == "draft":
            self.state.draft.status = "adopted" if vote.passed else "rejected"
            requires_approval = self.requires_user_approval()
            self.state.result = MeetingResult(
                outcome="pending_user" if vote.passed and requires_approval else ("adopted" if vote.passed else "rejected"),
                draft_version=self.state.draft.version,
                draft_hash=self.state.draft.version_hash(),
                yes=vote.yes,
                no=vote.no,
                abstain=vote.abstain,
                requires_user_approval=requires_approval,
                reason=vote.note,
            )
            if vote.passed and requires_approval:
                self.state.phase = "awaiting_user"
                self._emit("awaiting_user", payload=self.state.result.model_dump())
            else:
                self.state.phase = "completed"
                self._emit("session_completed", payload=self.state.result.model_dump())
            return

    def _apply_motion(self, motion: Motion) -> None:
        if motion.type == "close_debate":
            if self.stage.id == "general_debate":
                has_amendments = any(item.status == "proposed" for item in self.state.amendments)
                self.advance("amendment_vote" if has_amendments else "plenary_debate")
            elif self.stage.id == "plenary_debate":
                has_amendments = any(item.status == "proposed" for item in self.state.amendments)
                self.advance("amendment_vote" if has_amendments else "final_vote")
            elif self.stage.id == "committee_drafting":
                self.advance("final_vote")
            else:
                self.advance()
        elif motion.type in {"adjourn_meeting", "suspend_meeting"}:
            self.state.phase = "completed"
            self.state.result = MeetingResult(
                outcome="rejected",
                draft_version=self.state.draft.version,
                draft_hash=self.state.draft.version_hash(),
                requires_user_approval=False,
                reason=f"会议因 {motion.type} 结束",
            )
            self._emit("session_completed", payload=self.state.result.model_dump())

    def _apply_amendment(self, amendment: Amendment) -> None:
        draft = self.state.draft
        if amendment.base_version != draft.version:
            raise MeetingError(
                f"修正案基于版本 {amendment.base_version}，当前版本 {draft.version}，已过期"
            )
        if amendment.operation == "replace":
            draft.clauses[amendment.clause_index] = amendment.text
        elif amendment.operation == "delete":
            del draft.clauses[amendment.clause_index]
        elif amendment.operation == "insert":
            draft.clauses.insert(amendment.clause_index, amendment.text)
        draft.version += 1
        draft.status = "drafting"
        self._emit(
            "amendment_adopted",
            payload={"amendment_id": amendment.id, "draft_version": draft.version, "hash": draft.version_hash()},
        )

    # -- 推进与解析 ---------------------------------------------------

    def advance(self, stage_id: str | None = None) -> None:
        current_index = self.state.stage_index
        if stage_id:
            matches = [index for index, stage in enumerate(self.chamber.stages) if stage.id == stage_id]
            if not matches:
                raise MeetingError(f"议事厅 {self.chamber.id} 没有阶段 {stage_id}")
            self.state.stage_index = matches[0]
        else:
            self.state.stage_index = current_index + 1
        if self.state.stage_index >= len(self.chamber.stages):
            raise MeetingError("已经超过最后一个阶段")
        self.state.stage_id = self.chamber.stages[self.state.stage_index].id
        self._emit("stage_changed", payload={"stage": self.state.stage_id, "index": self.state.stage_index})

    def _actor(self, actor_id: str | None) -> Participant:
        if not actor_id:
            raise MeetingError("该动作需要 actor")
        for participant in self.participants:
            if participant.id == actor_id:
                return participant
        raise MeetingError(f"未知参与者: {actor_id}")

    def _motion_for(self, motion_id: str) -> Motion | None:
        for motion in self.state.motions:
            if motion.id == motion_id:
                return motion
        return None

    def _amendment_for(self, amendment_id: str) -> Amendment | None:
        for amendment in self.state.amendments:
            if amendment.id == amendment_id:
                return amendment
        return None

    def _resolve_target(self, action: ScenarioAction) -> tuple[str, str]:
        target_type = action.target_type
        target_id = action.target_id
        if target_type is None:
            if self.stage.id == "amendment_vote":
                target_type = "amendment"
            elif self.stage.id == "final_vote":
                target_type = "draft"
            else:
                target_type = "motion"
        if target_type == "draft":
            target_id = target_id or self.state.draft.id
        elif target_type == "amendment":
            if target_id is None:
                pending = [item for item in self.state.amendments if item.status == "proposed"]
                if not pending:
                    raise MeetingError("没有待表决的修正案")
                target_id = pending[-1].id
        elif target_type == "motion":
            if target_id is None:
                pending = [item for item in self.state.motions if item.status == "proposed"]
                if not pending:
                    raise MeetingError("没有待表决的动议")
                target_id = pending[-1].id
        return target_type, target_id

    def _rule_for(self, target_type: str, motion: Motion | None) -> VoteRule:
        if target_type == "motion" and motion:
            config = MOTION_MODULES.get(motion.type)
            if config and config.vote_kind == "procedural":
                return self.chamber.voting.procedural
        return self.chamber.voting.substantive
