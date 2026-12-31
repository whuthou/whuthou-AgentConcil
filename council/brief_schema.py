"""用户议题简报（MeetingBrief）。

Brief 是“用户想讨论什么、希望议会往哪走”的输入；它不直接替议会表决，
而是被转换成 MeetingScenario / MultiChamberScenario 的 topic、agenda、draft。
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MeetingBrief(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: str
    background: str = ""
    question: str = ""
    desired_output: str = "decision"
    direction: str = ""
    position: str = ""
    constraints: list[str] = Field(default_factory=list)
    red_lines: list[str] = Field(default_factory=list)
    draft: str = ""
    structure: str | None = None

    @field_validator("topic")
    @classmethod
    def _topic_not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("topic 不能为空")
        return value

    @field_validator("constraints", "red_lines", mode="before")
    @classmethod
    def _split_lines(cls, value):
        if value is None:
            return []
        if isinstance(value, str):
            parts = [value]
            for separator in ("\n", "；", ";"):
                parts = [piece for part in parts for piece in part.split(separator)]
            return [part.strip() for part in parts if part.strip()]
        return value


__all__ = ["MeetingBrief"]
