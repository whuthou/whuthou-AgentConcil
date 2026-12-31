"""Council 插件契约（Phase 0）。

这些 Protocol 是 Phase 2 代码插件的稳定接口；Phase 0/1 只使用数据插件，
但契约与内置实现保持同形，避免以后两套 API。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from .meeting_schema import ScenarioAction, VoteRecord
from .parliament_schema import VoteRule


@dataclass(frozen=True)
class AgentRequest:
    actor_id: str
    stage: str
    prompt: str
    schema: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResponse:
    raw: str
    action: ScenarioAction | None = None
    usage: dict[str, Any] = field(default_factory=dict)


@runtime_checkable
class AgentBackend(Protocol):
    async def complete(self, request: AgentRequest) -> AgentResponse: ...


@dataclass(frozen=True)
class TallyContext:
    chamber_id: str
    motion_type: str | None
    target_type: str
    target_id: str
    expected_seats: int
    voting_participants: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class TallyResult:
    yes: int
    no: int
    abstain: int
    passed: bool
    vetoed: bool = False
    veto_holders: list[str] = field(default_factory=list)
    note: str = ""


@runtime_checkable
class TallyPolicy(Protocol):
    name: str

    def tally(self, vote: VoteRecord, rule: VoteRule, context: TallyContext) -> TallyResult: ...


@runtime_checkable
class Renderer(Protocol):
    name: str

    def render_minutes(self, state: Any) -> str: ...


@dataclass(frozen=True)
class PluginEvent:
    type: str
    payload: dict[str, Any] = field(default_factory=dict)


@runtime_checkable
class EventSink(Protocol):
    def emit(self, event: PluginEvent) -> None: ...


@runtime_checkable
class PluginContext(Protocol):
    """插件注册时拿到的受限上下文；插件不能直接写会议状态。"""

    plugin_id: str
    plugin_version: str
    root: Path
    events: EventSink

    def register_persona_source(self, source: Any) -> None: ...
    def register_agent_backend(self, name: str, backend: AgentBackend) -> None: ...
    def register_tally_policy(self, name: str, policy: TallyPolicy) -> None: ...
    def register_renderer(self, name: str, renderer: Renderer) -> None: ...


__all__ = [
    "AgentBackend",
    "AgentRequest",
    "AgentResponse",
    "EventSink",
    "PluginContext",
    "PluginEvent",
    "Renderer",
    "TallyContext",
    "TallyPolicy",
    "TallyResult",
]
