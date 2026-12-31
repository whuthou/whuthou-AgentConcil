"""会议运行时模型：参与者、动议、修正案、表决、事件与状态。"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .parliament_schema import ParliamentConfig

Phase = Literal["in_session", "awaiting_user", "completed", "failed"]
MotionStatus = Literal["proposed", "adopted", "rejected", "withdrawn"]
AmendmentStatus = Literal["proposed", "adopted", "rejected", "withdrawn"]
VoteTarget = Literal["motion", "amendment", "draft"]
VoteChoice = Literal["aye", "nay", "abstain"]
UserDecisionKind = Literal["approve", "reject", "return"]


class Participant(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    role_id: str = "member"
    persona_id: str | None = None
    voting: bool | None = None
    neutrality: bool | None = None


class AgendaItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    description: str = ""
    kind: Literal["open", "decision", "meta", "emergency"] = "decision"


class Draft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = "draft-1"
    title: str
    version: int = 0
    clauses: list[str] = Field(default_factory=list)
    sponsors: list[str] = Field(default_factory=list)
    status: Literal["drafting", "voting", "adopted", "rejected"] = "drafting"

    def version_hash(self) -> str:
        import hashlib
        import json

        payload = json.dumps({"title": self.title, "version": self.version, "clauses": self.clauses}, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]


class Amendment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    target_id: str
    base_version: int
    clause_index: int
    operation: Literal["replace", "delete", "insert"] = "replace"
    text: str
    reason: str = ""
    author_id: str
    status: AmendmentStatus = "proposed"


class Motion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    type: str
    actor_id: str
    target_id: str | None = None
    text: str = ""
    status: MotionStatus = "proposed"


class VoteRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    target_type: VoteTarget
    target_id: str
    target_version: int | None = None
    target_hash: str = ""
    kind: Literal["procedural", "substantive"] = "substantive"
    rule: str
    denominator: str
    quorum_required: int
    quorum_met: bool = True
    choices: dict[str, VoteChoice] = Field(default_factory=dict)
    yes: int = 0
    no: int = 0
    abstain: int = 0
    passed: bool = False
    vetoed: bool = False
    veto_holders: list[str] = Field(default_factory=list)
    closed: bool = False
    note: str = ""


class MeetingEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seq: int
    type: str
    actor_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: str = ""


class UserDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: UserDecisionKind
    reason: str = ""
    at: str = ""


class MeetingResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    outcome: Literal["adopted", "rejected", "returned", "pending_user"] = "pending_user"
    draft_version: int = 0
    draft_hash: str = ""
    yes: int = 0
    no: int = 0
    abstain: int = 0
    requires_user_approval: bool = True
    reason: str = ""


class MeetingState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    parliament: ParliamentConfig
    chamber_id: str
    track_id: str
    topic: str
    background: str = ""
    participants: list[Participant] = Field(default_factory=list)
    agenda: list[AgendaItem] = Field(default_factory=list)
    draft: Draft
    stage_index: int = 0
    stage_id: str = ""
    phase: Phase = "in_session"
    motions: list[Motion] = Field(default_factory=list)
    amendments: list[Amendment] = Field(default_factory=list)
    votes: list[VoteRecord] = Field(default_factory=list)
    events: list[MeetingEvent] = Field(default_factory=list)
    result: MeetingResult | None = None
    user_decision: UserDecision | None = None
    created_at: str = ""
    updated_at: str = ""

    def next_seq(self) -> int:
        return len(self.events) + 1


class ScenarioAction(BaseModel):
    """一个脚本化动作；用于 dry run，也可作为 Agent 动作的 wire 格式。"""

    model_config = ConfigDict(extra="forbid")

    action: Literal[
        "open",
        "adopt_agenda",
        "speak",
        "amend",
        "move",
        "vote",
        "close_vote",
        "user_decision",
        "archive",
    ]
    actor: str | None = None
    text: str = ""
    reason: str = ""
    target_type: VoteTarget | None = None
    target_id: str | None = None
    motion: str | None = None
    choice: VoteChoice | None = None
    clause_index: int | None = None
    decision: UserDecisionKind | None = None


class MeetingScenario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    parliament: str
    chamber_id: str = "plenary"
    track_id: str | None = None
    topic: str
    background: str = ""
    agenda: list[AgendaItem] = Field(default_factory=list)
    draft: Draft
    participants: list[Participant] = Field(default_factory=list)
    script: list[ScenarioAction] = Field(default_factory=list)
    notes: str = ""

    @field_validator("session_id", "topic")
    @classmethod
    def _not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("session_id/topic 不能为空")
        return value


class ChamberAssignment(BaseModel):
    """跨厅会议中一个议事厅的参与者；同一 persona 可在不同厅担任不同角色。"""

    model_config = ConfigDict(extra="forbid")

    chamber_id: str
    participants: list[Participant] = Field(default_factory=list)


class MultiChamberScenario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    parliament: str
    track_id: str
    topic: str
    background: str = ""
    agenda: list[AgendaItem] = Field(default_factory=list)
    draft: Draft
    chambers: list[ChamberAssignment] = Field(default_factory=list)
    notes: str = ""


class ChamberRunSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chamber_id: str
    phase: str
    outcome: str
    draft_version: int
    draft_hash: str
    yes: int = 0
    no: int = 0
    abstain: int = 0
    vetoed: bool = False
    veto_holders: list[str] = Field(default_factory=list)
    minutes_path: str = ""


class MultiChamberState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    track_id: str
    topic: str
    draft_version: int = 0
    draft_hash: str = ""
    phase: Literal["in_session", "awaiting_user", "completed", "failed"] = "in_session"
    outcome: Literal["adopted", "rejected", "returned", "pending_user"] = "pending_user"
    chamber_runs: list[ChamberRunSummary] = Field(default_factory=list)
    veto_review: bool = False
    veto_holders: list[str] = Field(default_factory=list)
    user_decision: UserDecision | None = None
    created_at: str = ""
    updated_at: str = ""
