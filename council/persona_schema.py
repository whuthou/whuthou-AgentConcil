"""人物内核（Persona Kernel）与会议简报（Session Brief）的数据模型。

设计要点：
1. Persona 是长期、无议题的思想载体；不存固定议题立场。
2. Session 是临时简报：议题、背景、规则、世界状态、决策标准。
3. 运行时由 Agent 生成 PositionBrief，而不是从人物卡里背立场。
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

FidelityLevel = Literal["documented", "inferred", "contested", "unknown"]
SourceKind = Literal["primary", "secondary", "critical", "reference", "other"]
Reliability = Literal["high", "medium", "low", "unknown"]
PersonaMode = Literal["research", "curated", "hybrid", "fictional"]
AgendaType = Literal["open", "decision", "meta"]
DossierStatus = Literal["draft", "needs_user", "complete"]

ROLE_LABELS: dict[str, str] = {
    "member": "议员",
    "speaker": "议长",
    "clerk": "书记",
    "fact_checker": "事实核查员",
    "devil_advocate": "魔鬼代言人",
    "expert": "专家",
    "proposer": "提案人",
    "opposition": "反对党议员",
    "independent": "独立议员",
    "whip": "党鞭",
}


# ---------------------------------------------------------------------------
# 来源与保真度
# ---------------------------------------------------------------------------


class PersonaSource(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    author: str = ""
    year: str = ""
    kind: SourceKind = "secondary"
    url: str = ""
    citation: str = ""
    notes: str = ""
    reliability: Reliability = "medium"

    @field_validator("year", mode="before")
    @classmethod
    def _coerce_year(cls, value: Any) -> str:
        return "" if value is None else str(value)

    @field_validator("id", "title")
    @classmethod
    def _not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("来源 id/title 不能为空")
        return value


class Belief(BaseModel):
    """一条世界观信念，必须能追溯到来源或明确标为推断。"""

    model_config = ConfigDict(extra="forbid")

    topic: str
    statement: str
    fidelity: FidelityLevel = "documented"
    source_ids: list[str] = Field(default_factory=list)


class Tension(BaseModel):
    """人物思想中的内在矛盾或历史争议。"""

    model_config = ConfigDict(extra="forbid")

    title: str
    description: str
    fidelity: FidelityLevel = "inferred"
    source_ids: list[str] = Field(default_factory=list)


class FidelityNotes(BaseModel):
    model_config = ConfigDict(extra="forbid")

    documented: list[str] = Field(default_factory=list)
    inferred: list[str] = Field(default_factory=list)
    contested: list[str] = Field(default_factory=list)
    era_horizon: str = ""
    confidence: Literal["high", "medium", "low"] = "medium"
    curator_notes: str = ""


# ---------------------------------------------------------------------------
# 人物内核
# ---------------------------------------------------------------------------


class PersonaIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = ""
    era: str = ""
    nationality: str = ""
    roles: list[str] = Field(default_factory=list)
    faction: str = ""
    context: str = ""
    bio: str = ""


class PersonaWorldview(BaseModel):
    model_config = ConfigDict(extra="forbid")

    core_values: list[str] = Field(default_factory=list)
    beliefs: list[Belief] = Field(default_factory=list)
    view_of_power: str = ""
    view_of_human_nature: str = ""
    view_of_change: str = ""
    intellectual_tradition: str = ""


class DecisionHeuristics(BaseModel):
    """“遇到新问题会怎么想”比“他支持什么政策”更重要。"""

    model_config = ConfigDict(extra="forbid")

    questions: list[str] = Field(default_factory=list)
    evidence_preferences: list[str] = Field(default_factory=list)
    risk_attitude: str = ""
    time_horizon: str = ""
    compromise_style: str = ""
    decision_speed: str = ""
    uncertainty_style: str = ""


class Rhetoric(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tone: str = ""
    pace: str = ""
    devices: list[str] = Field(default_factory=list)
    tics: list[str] = Field(default_factory=list)
    address: str = ""
    sample_lines: list[str] = Field(default_factory=list)


class PersonaQuickProfile(BaseModel):
    """可选的粗略坐标，仅供快速演示；明确不是人物卡的核心。"""

    model_config = ConfigDict(extra="forbid")

    economic: int = Field(0, ge=-10, le=10)
    social: int = Field(0, ge=-10, le=10)
    foreign: int = Field(0, ge=-10, le=10)
    institutional: int = Field(0, ge=-10, le=10)
    note: str = "粗略坐标，仅用于快速演示，不进入正式推理。"


class PersonaQuote(BaseModel):
    """人物内核里的关键引文；必须绑定来源，禁止无出处引文。"""

    model_config = ConfigDict(extra="forbid")

    quote: str
    source_id: str
    context: str = ""
    interpretation: str = ""
    fidelity: FidelityLevel = "documented"


class PersonaCard(BaseModel):
    """长期、无议题的人物内核。"""

    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    mode: PersonaMode = "curated"
    identity: PersonaIdentity
    source_canon: list[PersonaSource] = Field(default_factory=list)
    quotes: list[PersonaQuote] = Field(default_factory=list)
    worldview: PersonaWorldview = Field(default_factory=PersonaWorldview)
    decision_heuristics: DecisionHeuristics = Field(default_factory=DecisionHeuristics)
    rhetoric: Rhetoric = Field(default_factory=Rhetoric)
    tensions: list[Tension] = Field(default_factory=list)
    blind_spots: list[str] = Field(default_factory=list)
    red_lines: list[str] = Field(default_factory=list)
    era_horizon: str = ""
    fidelity: FidelityNotes = Field(default_factory=FidelityNotes)
    quick_profile: PersonaQuickProfile | None = None
    disclaimer: str = ""
    source_notes: str = ""
    version: str = "0.1"
    research_spec_id: str = ""
    open_questions: list[str] = Field(default_factory=list)
    created_at: str = ""

    @field_validator("id", "name")
    @classmethod
    def _not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("persona id/name 不能为空")
        return value

    def source_ids(self) -> set[str]:
        return {source.id for source in self.source_canon}

    def source_by_id(self, source_id: str) -> PersonaSource | None:
        for source in self.source_canon:
            if source.id == source_id:
                return source
        return None


# ---------------------------------------------------------------------------
# 研究任务与研究档案
# ---------------------------------------------------------------------------


class PersonaRequest(BaseModel):
    """用户/Lead 对“要研究谁”的简要请求。"""

    model_config = ConfigDict(extra="forbid")

    persona_id: str
    name: str
    period: str = ""
    scope: str = ""
    context: str = ""
    focus_questions: list[str] = Field(default_factory=list)
    priority: Literal["light", "deep"] = "light"
    notes: str = ""


class PersonaResearchSpec(BaseModel):
    """Lead 发给子 agent 的研究模板：只有要求，不预写人物内容。"""

    model_config = ConfigDict(extra="forbid")

    spec_id: str
    persona_id: str
    name: str
    period: str = ""
    scope: str = ""
    research_questions: list[str] = Field(default_factory=list)
    required_sources: list[str] = Field(default_factory=list)
    output_schema: str = "PersonaDossier"
    fidelity_rules: list[str] = Field(default_factory=list)
    disclaimers: list[str] = Field(default_factory=list)
    priority: Literal["light", "deep"] = "light"
    notes: str = ""


class DossierQuote(PersonaQuote):
    """研究阶段收集的关键引文；合并时转为 PersonaQuote。"""

    pass


class PersonaDossier(BaseModel):
    """子 agent 的研究成果。合并前允许不完整；status 标明是否需用户决策。"""

    model_config = ConfigDict(extra="forbid")

    spec_id: str
    persona_id: str
    status: DossierStatus = "draft"
    identity: PersonaIdentity
    source_canon: list[PersonaSource] = Field(default_factory=list)
    quotes: list[DossierQuote] = Field(default_factory=list)
    worldview: PersonaWorldview = Field(default_factory=PersonaWorldview)
    decision_heuristics: DecisionHeuristics = Field(default_factory=DecisionHeuristics)
    rhetoric: Rhetoric = Field(default_factory=Rhetoric)
    tensions: list[Tension] = Field(default_factory=list)
    blind_spots: list[str] = Field(default_factory=list)
    red_lines: list[str] = Field(default_factory=list)
    era_horizon: str = ""
    fidelity: FidelityNotes = Field(default_factory=FidelityNotes)
    open_questions: list[str] = Field(default_factory=list)
    curator_notes: str = ""


# ---------------------------------------------------------------------------
# 会议简报
# ---------------------------------------------------------------------------


class SessionRules(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seats: int | None = None
    quorum: int | None = None
    threshold: float = 0.6667
    rounds: int = 2
    speaking_limit: int = 300
    tie_rule: str = "status_quo"
    user_approval: bool = True
    meta_threshold: float | None = None
    recusal_policy: str = "agents_decide"  # 不强制回避；议会可自行决定
    notes: str = ""


class WorldState(BaseModel):
    """游戏/情景决策所需的世界状态；情报不足时写入 intelligence_gaps。"""

    model_config = ConfigDict(extra="forbid")

    scenario: str = ""
    game: str = ""
    faction: str = ""
    date: str = ""
    state: dict[str, Any] = Field(default_factory=dict)
    available_actions: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    intelligence_gaps: list[str] = Field(default_factory=list)


class Assignment(BaseModel):
    """一个席位：要么绑定 persona，要么绑定程序角色。"""

    model_config = ConfigDict(extra="forbid")

    role: str = "member"
    persona: str | None = None
    procedural: str | None = None
    name: str | None = None
    seat: int | None = None

    @field_validator("role")
    @classmethod
    def _role_not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("assignment.role 不能为空")
        return value


class SessionBrief(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    agenda_type: AgendaType = "decision"
    topic: str
    background: str = ""
    current_rules: dict[str, Any] = Field(default_factory=dict)
    options: list[str] = Field(default_factory=list)
    decision_criteria: list[str] = Field(default_factory=list)
    world_state: WorldState | None = None
    rules: SessionRules = Field(default_factory=SessionRules)
    assignments: list[Assignment] = Field(default_factory=list)
    user_authority: list[str] = Field(default_factory=list)
    deliverables: list[str] = Field(default_factory=list)
    notes: str = ""

    @field_validator("topic")
    @classmethod
    def _topic_not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("session.topic 不能为空")
        return value


# ---------------------------------------------------------------------------
# 运行时立场与编译产物
# ---------------------------------------------------------------------------


class PositionEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim: str
    source: str
    quote: str = ""
    fidelity: FidelityLevel = "documented"


class PositionBrief(BaseModel):
    """议员拿到议题后的结构化立场；不是人物卡的一部分。"""

    model_config = ConfigDict(extra="forbid")

    persona_id: str
    session_id: str
    issue_framing: str
    stakes: list[str] = Field(default_factory=list)
    principles: list[str] = Field(default_factory=list)
    provisional_position: str
    confidence: float = Field(0.5, ge=0.0, le=1.0)
    evidence: list[PositionEvidence] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    what_would_change_my_mind: list[str] = Field(default_factory=list)
    fidelity_flags: list[str] = Field(default_factory=list)


class ProceduralRole(BaseModel):
    """议长/书记/事实核查等程序角色；不是人物。"""

    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    role: str
    neutrality: bool = True
    voting: bool = False
    duties: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    style: str = ""


class CompiledPrompt(BaseModel):
    """人物/程序角色 + 会议简报编译出的运行时提示词。"""

    model_config = ConfigDict(extra="forbid")

    session_id: str
    persona_id: str | None = None
    procedural_role: str | None = None
    name: str
    role: str
    voting: bool = True
    neutrality: bool = False
    duties: list[str] = Field(default_factory=list)
    system_prompt: str = ""
    position_schema: dict[str, Any] = Field(default_factory=dict)
