"""模块化议会结构：可组装的 Chamber / Seat / Voting / Motion / Track 配置。

这一层只描述“议会长什么样”，不执行辩论。Lead 根据用户请求或议会决议，
选择模块、覆盖参数、组装成一份 ParliamentConfig，再由会议引擎消费。
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ChamberKind = Literal["plenary", "committee", "executive", "constitutional", "working_group"]
SeatMode = Literal["all_members", "fixed", "permanent_plus_elected"]
VoteThreshold = Literal["simple_majority", "two_thirds", "consensus", "custom"]
VoteDenominator = Literal["present_and_voting", "all_seats"]
TieRule = Literal["revote_then_reject", "status_quo", "chair_decides"]
MotionKind = Literal["procedural", "substantive", "information", "structural"]
VoteKind = Literal["procedural", "substantive"]
RoleKind = Literal["member", "presiding", "secretariat", "verification", "drafting", "observer", "permanent"]
StageKind = Literal["call_to_order", "agenda", "debate", "committee", "amendment", "vote", "review", "ratification", "archive"]
AgendaType = Literal["open", "decision", "meta", "emergency"]
ProvenanceSource = Literal["preset", "user_request", "parliament_resolution"]


# ---------------------------------------------------------------------------
# 席位与角色
# ---------------------------------------------------------------------------


class SeatConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: SeatMode = "all_members"
    total: int | None = Field(None, ge=1)
    permanent: int = Field(0, ge=0)
    elected: int = Field(0, ge=0)
    observers: int = Field(0, ge=0)
    selection: str = "assignment"  # assignment | election | rotation
    permanent_members: list[str] = Field(default_factory=list)
    notes: str = ""

    @field_validator("total")
    @classmethod
    def _total_positive(cls, value: int | None) -> int | None:
        if value is not None and value < 1:
            raise ValueError("seats.total 必须 >= 1")
        return value


class RoleConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    kind: RoleKind = "member"
    count: int = Field(1, ge=1)
    voting: bool = True
    neutrality: bool = False
    duties: list[str] = Field(default_factory=list)
    notes: str = ""


# ---------------------------------------------------------------------------
# 表决
# ---------------------------------------------------------------------------


class VetoConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = True
    holders: list[str] = Field(default_factory=list)
    scope: Literal["substantive_only", "all"] = "substantive_only"
    effect: Literal["block", "delay"] = "block"
    review: Literal["none", "assembly_debate", "emergency_session", "user"] = "assembly_debate"
    notes: str = ""


class VoteRule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    threshold: VoteThreshold = "simple_majority"
    denominator: VoteDenominator = "present_and_voting"
    value: float | None = Field(None, ge=0.0, le=1.0, description="custom 阈值，如 0.6667")
    abstention: Literal["ignore", "count_as_no"] = "ignore"
    tie: TieRule = "revote_then_reject"
    veto: VetoConfig | None = None

    @field_validator("value")
    @classmethod
    def _value_required_for_custom(cls, value: float | None, info: Any) -> float | None:
        if info.data.get("threshold") == "custom" and value is None:
            raise ValueError("threshold=custom 时必须提供 value")
        return value


class VotingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    procedural: VoteRule = Field(default_factory=VoteRule)
    substantive: VoteRule = Field(default_factory=VoteRule)
    roll_call: bool = True
    explanation_of_vote: bool = True


# ---------------------------------------------------------------------------
# 动议与阶段
# ---------------------------------------------------------------------------


class MotionConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    kind: MotionKind = "procedural"
    vote_kind: VoteKind = "procedural"
    precedence: int = 0
    debatable: bool = False
    description: str = ""


class StageConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    kind: StageKind = "debate"
    allowed_motions: list[str] = Field(default_factory=list)
    timebox_minutes: int | None = Field(None, ge=1)
    description: str = ""


# ---------------------------------------------------------------------------
# 议事厅与轨道
# ---------------------------------------------------------------------------


class ChamberConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    kind: ChamberKind = "plenary"
    seats: SeatConfig = Field(default_factory=SeatConfig)
    quorum: float = Field(0.5, gt=0.0, le=1.0, description="作出决定所需的最低出席比例")
    roles: list[RoleConfig] = Field(default_factory=list)
    voting: VotingConfig = Field(default_factory=VotingConfig)
    motions: list[MotionConfig] = Field(default_factory=list)
    stages: list[StageConfig] = Field(default_factory=list)
    description: str = ""

    @field_validator("id", "name")
    @classmethod
    def _not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("chamber id/name 不能为空")
        return value

    def voting_roles(self) -> list[RoleConfig]:
        return [role for role in self.roles if role.voting]


class TrackConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    agenda_types: list[AgendaType] = Field(default_factory=list)
    chambers: list[str] = Field(default_factory=list)
    user_approval: bool = True
    description: str = ""

    @field_validator("chambers")
    @classmethod
    def _non_empty_chambers(cls, value: list[str]) -> list[str]:
        if not value:
            raise ValueError("track.chambers 不能为空")
        return value


class UserAuthorityConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    final_approval: bool = True
    can_veto: bool = True
    can_return: bool = True
    can_convene_emergency: bool = True
    can_override_veto: bool = False
    binding_default: bool = False
    notes: str = ""


class Provenance(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: ProvenanceSource = "preset"
    request_id: str = ""
    resolution_id: str = ""
    authorized_by: str = ""
    based_on_version: str = ""
    user_approved: bool = False
    notes: str = ""
    created_at: str = ""


class ParliamentConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    version: str = "0.1"
    description: str = ""
    chambers: list[ChamberConfig] = Field(default_factory=list)
    tracks: list[TrackConfig] = Field(default_factory=list)
    user_authority: UserAuthorityConfig = Field(default_factory=UserAuthorityConfig)
    defaults: dict[str, Any] = Field(default_factory=dict)
    provenance: Provenance = Field(default_factory=Provenance)

    def chamber(self, chamber_id: str) -> ChamberConfig | None:
        for chamber in self.chambers:
            if chamber.id == chamber_id:
                return chamber
        return None

    def track_for(self, agenda_type: str) -> TrackConfig | None:
        for track in self.tracks:
            if agenda_type in track.agenda_types:
                return track
        return None


# ---------------------------------------------------------------------------
# 组装请求
# ---------------------------------------------------------------------------


class ChamberRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    module: str
    id: str | None = None
    name: str | None = None
    overrides: dict[str, Any] = Field(default_factory=dict)


class TrackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    module: str
    id: str | None = None
    label: str | None = None
    overrides: dict[str, Any] = Field(default_factory=dict)


class ParliamentRequest(BaseModel):
    """Lead 的组装输入。

    - `preset`：基础模板；为空 chambers/tracks 时使用 preset。
    - `chambers` / `tracks`：完整替换或追加模块；用于用户指定结构。
    - `provenance`：记录来源（用户请求 / 议会决议 / preset）。
    """

    model_config = ConfigDict(extra="forbid")

    id: str
    name: str | None = None
    preset: str = "minimal"
    version: str = "0.1"
    description: str = ""
    chambers: list[ChamberRequest] = Field(default_factory=list)
    tracks: list[TrackRequest] = Field(default_factory=list)
    user_authority: dict[str, Any] = Field(default_factory=dict)
    provenance: dict[str, Any] = Field(default_factory=dict)
    notes: str = ""

    @field_validator("id")
    @classmethod
    def _id_not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("request.id 不能为空")
        return value


class ParliamentChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str
    kind: Literal["added", "removed", "changed"]
    before: Any = None
    after: Any = None


class ParliamentDiff(BaseModel):
    model_config = ConfigDict(extra="forbid")

    changes: list[ParliamentChange] = Field(default_factory=list)
    summary: str = ""

    @property
    def empty(self) -> bool:
        return not self.changes

