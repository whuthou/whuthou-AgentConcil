"""模式一：参谋圆桌（Advisory Council）的数据模型。

与正式会议不同，参谋圆桌不产生正式决议，只产生结构化建议：
- 每位参谋独立意见；
- 一个独立 fact_checker 核查关键 claim；
- 核查结果回灌给参谋，允许修正；
- 主席综合，输出建议、分歧、假设、未知、风险。
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Confidence = Literal["low", "medium", "high"]
ClaimStatus = Literal["supported", "unsupported", "contested", "unknown"]


class EvidenceItem(BaseModel):
    """由主 Agent / 用户提供的证据包条目。

    参谋圆桌本身不联网；核查员优先依据这些证据判断 claim。
    """

    model_config = ConfigDict(extra="ignore")

    id: str = ""
    title: str = ""
    url: str = ""
    snippet: str = ""
    source: str = ""


class KeyClaim(BaseModel):
    model_config = ConfigDict(extra="ignore")

    claim: str
    basis: Literal["context", "general", "assumption"] = "assumption"
    confidence: Confidence = "medium"


class AdvisorOpinion(BaseModel):
    model_config = ConfigDict(extra="ignore")

    advisor_id: str
    name: str
    position: str = ""
    recommendation: str = ""
    key_claims: list[KeyClaim] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    confidence: Confidence = "medium"


class FactCheckItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    claim: str
    status: ClaimStatus = "unknown"
    note: str = ""
    correction: str = ""
    evidence_ids: list[str] = Field(default_factory=list)


class FactCheckReport(BaseModel):
    model_config = ConfigDict(extra="ignore")

    items: list[FactCheckItem] = Field(default_factory=list)
    evidence_gaps: list[str] = Field(default_factory=list)
    summary: str = ""
    reliability: Confidence = "low"


class RevisedOpinion(BaseModel):
    model_config = ConfigDict(extra="ignore")

    advisor_id: str
    name: str
    changed: bool = False
    reason: str = ""
    final_recommendation: str = ""
    remaining_disagreements: list[str] = Field(default_factory=list)
    confidence: Confidence = "medium"


class AdvisoryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str
    context: str = ""
    options: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    personas: list[str] = Field(default_factory=lambda: ["hamilton", "lincoln", "mandela"])
    stakes: Literal["low", "medium", "high"] = "medium"
    desired_output: str = "recommendation"
    time_budget_seconds: int = 180
    evidence: list[EvidenceItem] = Field(default_factory=list)

    @field_validator("evidence", mode="before")
    @classmethod
    def _coerce_evidence(cls, value):
        if value is None:
            return []
        if isinstance(value, str):
            value = [value]
        if isinstance(value, dict):
            value = [value]
        items = []
        for item in value:
            if isinstance(item, str):
                items.append({"snippet": item})
            else:
                items.append(item)
        return items

    @field_validator("question")
    @classmethod
    def _question_not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("question 不能为空")
        return value

    @field_validator("constraints", mode="before")
    @classmethod
    def _split_constraints(cls, value):
        if value is None:
            return []
        if isinstance(value, str):
            parts = [value]
            for separator in ("\n", "；", ";"):
                parts = [piece for part in parts for piece in part.split(separator)]
            return [part.strip() for part in parts if part.strip()]
        return value


class AdvisoryResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    question: str
    recommendation: str
    confidence: Confidence = "medium"
    consensus: str = ""
    dissents: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    evidence_gaps: list[str] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)
    initial_opinions: list[AdvisorOpinion] = Field(default_factory=list)
    fact_check: FactCheckReport = Field(default_factory=FactCheckReport)
    revised_opinions: list[RevisedOpinion] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    trace: list[dict] = Field(default_factory=list)


__all__ = [
    "AdvisorOpinion",
    "AdvisoryRequest",
    "AdvisoryResult",
    "Confidence",
    "EvidenceItem",
    "FactCheckItem",
    "FactCheckReport",
    "KeyClaim",
    "RevisedOpinion",
]
