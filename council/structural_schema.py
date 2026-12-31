"""模式二：结构性决议（StructuralResolution）。

议会讨论自身结构后，产出的不是自然语言草案，而是可校验的 changes：
  - 允许 target / operation 白名单；
  - 不能放宽用户最终批准权；
  - 只有用户批准后才能应用。
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

StructuralOperation = Literal["add", "remove", "replace", "set", "assert"]


class StructuralChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target: str
    operation: StructuralOperation
    value: Any = None
    rationale: str = ""

    @field_validator("target")
    @classmethod
    def _target_not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("target 不能为空")
        return value


class StructuralResolution(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resolution_id: str
    title: str
    changes: list[StructuralChange] = Field(default_factory=list)
    draft_version: int = 0
    draft_hash: str = ""
    votes: dict[str, int] = Field(default_factory=dict)
    dissent: list[str] = Field(default_factory=list)
    requires_user_approval: bool = True
    source_session: str = ""
    notes: str = ""

    @field_validator("resolution_id", "title")
    @classmethod
    def _not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("resolution_id/title 不能为空")
        return value


__all__ = ["StructuralChange", "StructuralOperation", "StructuralResolution"]
