"""数据模型：议员角色卡、会议配置、校验报告。

设计原则：
1. 角色卡是“可计算的政治坐标 + 可扮演的叙事设定”的组合。
2. 所有数值是风格化坐标（-10..10），不是科学量表；用于区分议员、计算相似度。
3. 程序性角色（议长、书记、事实核查）默认中立、无表决权。
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

ISSUES: tuple[str, ...] = (
    "economy",
    "welfare",
    "tax",
    "regulation",
    "environment",
    "immigration",
    "security",
    "civil_rights",
    "technology",
    "labor",
)

# 每个轴的 (-10, +10) 两端含义。仅用于展示，不宣称是科学量表。
ISSUE_LABELS: dict[str, tuple[str, str]] = {
    "economy": ("国家干预 / 再分配", "自由市场 / 企业主导"),
    "welfare": ("普惠福利 / 社会保护", "个人责任 / 削减福利"),
    "tax": ("高税 / 累进税", "低税 / 减税"),
    "regulation": ("强监管 / 公共利益优先", "放松监管 / 市场优先"),
    "environment": ("环保 / 减排优先", "增长 / 能源安全优先"),
    "immigration": ("开放 / 融入", "限制 / 同化"),
    "security": ("鸽派 / 多边合作", "鹰派 / 单边强硬"),
    "civil_rights": ("扩展权利 / 多元主义", "传统秩序 / 多数主义"),
    "technology": ("审慎 / 伦理优先", "加速 / 产业优先"),
    "labor": ("工会 / 劳工保护", "雇主灵活 / 市场定价"),
}

# 简短议题名，用于名册与“优先议题”展示。
ISSUE_NAMES: dict[str, str] = {
    "economy": "经济",
    "welfare": "福利",
    "tax": "税收",
    "regulation": "监管",
    "environment": "环境",
    "immigration": "移民",
    "security": "安全",
    "civil_rights": "公民权利",
    "technology": "科技",
    "labor": "劳工",
}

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

NEUTRAL_ROLES: frozenset[str] = frozenset({"speaker", "clerk", "fact_checker"})

RoleKind = Literal[
    "member",
    "speaker",
    "clerk",
    "fact_checker",
    "devil_advocate",
    "expert",
    "proposer",
    "opposition",
    "independent",
    "whip",
]

CardKind = Literal["meeting", "historical", "party", "custom", "stakeholder"]


# ---------------------------------------------------------------------------
# 角色卡子结构
# ---------------------------------------------------------------------------


class Ideology(BaseModel):
    """四轴风格化坐标，范围 -10..10。"""

    model_config = ConfigDict(extra="forbid")

    economic: int = Field(0, ge=-10, le=10)
    social: int = Field(0, ge=-10, le=10)
    foreign: int = Field(0, ge=-10, le=10)
    institutional: int = Field(0, ge=-10, le=10)


class Style(BaseModel):
    """语言与表演风格。"""

    model_config = ConfigDict(extra="forbid")

    tone: str = "克制"
    pace: str = "中速"
    devices: list[str] = Field(default_factory=list)
    tics: list[str] = Field(default_factory=list)
    address: str = "各位议员"


class RoleCard(BaseModel):
    """一张完整的议员角色卡。"""

    model_config = ConfigDict(extra="forbid")

    # 身份
    id: str
    name: str
    role: RoleKind = "member"
    role_label: str = ""
    kind: CardKind = "custom"
    archetype: str = ""
    faction: str = "独立"
    era: str = ""
    tagline: str = ""
    bio: str = ""
    brief: str = ""
    inferred_traits: list[str] = Field(default_factory=list)

    # 政治坐标与议题
    ideology: Ideology = Field(default_factory=Ideology)
    issue_stances: dict[str, int] = Field(default_factory=dict)
    core_values: list[str] = Field(default_factory=list)
    priorities: list[str] = Field(default_factory=list)

    # 行为约束
    red_lines: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    goals: list[str] = Field(default_factory=list)

    # 表演与论证
    style: Style = Field(default_factory=Style)
    tactics: list[str] = Field(default_factory=list)
    blind_spots: list[str] = Field(default_factory=list)
    knowledge: list[str] = Field(default_factory=list)
    evidence_preferences: list[str] = Field(default_factory=list)
    relationships: dict[str, str] = Field(default_factory=dict)

    # 程序性角色
    duties: list[str] = Field(default_factory=list)
    neutrality: bool = False
    voting: bool = True

    # 强度与元数据
    intensity: int = Field(3, ge=1, le=5)
    disclaimer: str = ""
    source_notes: str = ""
    keywords: list[str] = Field(default_factory=list)

    # 生成物
    system_prompt: str = ""
    fingerprint: str = ""

    @field_validator("issue_stances")
    @classmethod
    def _validate_issue_stances(cls, value: dict[str, int]) -> dict[str, int]:
        unknown = set(value) - set(ISSUES)
        if unknown:
            raise ValueError(f"未知议题轴: {sorted(unknown)}；可用: {list(ISSUES)}")
        for key, stance in value.items():
            if not -10 <= int(stance) <= 10:
                raise ValueError(f"{key} 的立场值必须在 -10..10 之间，实际 {stance}")
        return {k: int(v) for k, v in value.items()}

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("name 不能为空")
        return value

    @field_validator("intensity")
    @classmethod
    def _validate_intensity(cls, value: int) -> int:
        return int(value)

    def stances(self) -> dict[str, int]:
        """返回补齐所有议题轴后的立场字典。"""
        return {issue: int(self.issue_stances.get(issue, 0)) for issue in ISSUES}


# ---------------------------------------------------------------------------
# 会议配置
# ---------------------------------------------------------------------------


class Session(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: str
    context: str = ""
    rules: dict[str, Any] = Field(default_factory=dict)

    @field_validator("topic")
    @classmethod
    def _validate_topic(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("session.topic 不能为空")
        return value


class MemberSpec(BaseModel):
    """配置里的一个席位。

    常用字段显式声明；其余高级字段（ideology / core_values / issue_stances /
    style / tactics ...）可以通过额外字段直接写，也可以通过 overrides 写。
    """

    model_config = ConfigDict(extra="allow")

    id: str | None = None
    archetype: str = "custom"
    name: str | None = None
    variant: str | None = None
    brief: str | None = None
    intensity: int | None = Field(None, ge=1, le=5)
    enabled: bool = True


class CouncilConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session: Session
    members: list[MemberSpec]
    meta: dict[str, Any] = Field(default_factory=dict)

    @field_validator("members")
    @classmethod
    def _validate_members(cls, value: list[MemberSpec]) -> list[MemberSpec]:
        if not value:
            raise ValueError("members 不能为空")
        return value


# ---------------------------------------------------------------------------
# 校验报告
# ---------------------------------------------------------------------------


class ValidationIssue(BaseModel):
    level: Literal["error", "warning"]
    code: str
    message: str
    member_id: str | None = None


class ValidationReport(BaseModel):
    issues: list[ValidationIssue] = Field(default_factory=list)

    @property
    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.level == "error"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.level == "warning"]

    @property
    def ok(self) -> bool:
        return not self.errors

    def add(self, level: Literal["error", "warning"], code: str, message: str, member_id: str | None = None) -> None:
        self.issues.append(ValidationIssue(level=level, code=code, message=message, member_id=member_id))

    def render(self) -> str:
        lines: list[str] = []
        for issue in self.issues:
            prefix = "ERROR" if issue.level == "error" else "WARN "
            where = f" [{issue.member_id}]" if issue.member_id else ""
            lines.append(f"{prefix} {issue.code}{where}: {issue.message}")
        if not lines:
            return "未发现问题。"
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# 辅助
# ---------------------------------------------------------------------------


def default_stances() -> dict[str, int]:
    return {issue: 0 for issue in ISSUES}


def stance_label(issue: str, value: int) -> str:
    low, high = ISSUE_LABELS.get(issue, ("低", "高"))
    if value <= -7:
        return f"强烈倾向「{low}」"
    if value <= -3:
        return f"倾向「{low}」"
    if value >= 7:
        return f"强烈倾向「{high}」"
    if value >= 3:
        return f"倾向「{high}」"
    return "中间 / 视具体条款而定"


def ideology_labels(ideology: Ideology) -> dict[str, str]:
    def axis(value: int, low: str, high: str) -> str:
        if value <= -3:
            return low
        if value >= 3:
            return high
        return "中间"

    return {
        "economic": axis(ideology.economic, "国家干预/再分配", "自由市场"),
        "social": axis(ideology.social, "进步/多元", "传统/秩序"),
        "foreign": axis(ideology.foreign, "鸽派/多边", "鹰派/单边"),
        "institutional": axis(ideology.institutional, "分权/改革", "集权/秩序"),
    }
