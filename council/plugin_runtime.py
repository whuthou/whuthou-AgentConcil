"""代码插件运行时（Phase 2）。

只加载 builtin 代码插件；工作区/已安装代码插件需要 allow_code=True。
插件通过 PluginContext 注册 backend/policy/renderer，不能直接改会议状态。
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .contracts import AgentBackend, PluginContext, Renderer, TallyPolicy
from .plugin_registry import PluginRecord, PluginRegistry

BackendFactory = Callable[..., AgentBackend]


class PluginRuntimeError(ValueError):
    """代码插件加载/激活失败。"""


@dataclass
class LoadedCodePlugin:
    plugin_id: str
    kind: str
    source: str
    entry: str
    active: bool = False
    error: str = ""


class _Context:
    def __init__(self, runtime: "PluginRuntime", record: PluginRecord) -> None:
        self.runtime = runtime
        self.plugin_id = record.id
        self.plugin_version = record.manifest.version
        self.root = record.root
        self.events = runtime.events

    def register_persona_source(self, source: Any) -> None:
        # Phase 2 不开放代码插件注册人物来源；数据插件走 registry。
        return None

    def register_agent_backend(self, name: str, backend: BackendFactory | AgentBackend) -> None:
        self.runtime.backends[name] = backend
        self.runtime.backend_sources[name] = self.plugin_id

    def register_tally_policy(self, name: str, policy: TallyPolicy) -> None:
        self.runtime.policies[name] = policy
        self.runtime.policy_sources[name] = self.plugin_id

    def register_renderer(self, name: str, renderer: Renderer) -> None:
        self.runtime.renderers[name] = renderer
        self.runtime.renderer_sources[name] = self.plugin_id


class _EventSink:
    def __init__(self) -> None:
        self.events: list[dict[str, Any]] = []

    def emit(self, event: Any) -> None:
        self.events.append({"type": getattr(event, "type", "plugin.event"), "payload": getattr(event, "payload", {})})


class PluginRuntime:
    def __init__(self, registry: PluginRegistry | None = None, allow_code: bool = False) -> None:
        self.registry = registry or PluginRegistry()
        self.allow_code = allow_code
        self.backends: dict[str, BackendFactory | AgentBackend] = {}
        self.policies: dict[str, TallyPolicy] = {}
        self.renderers: dict[str, Renderer] = {}
        self.backend_sources: dict[str, str] = {}
        self.policy_sources: dict[str, str] = {}
        self.renderer_sources: dict[str, str] = {}
        self.events = _EventSink()
        self.loaded: list[LoadedCodePlugin] = []
        self.errors: list[str] = []

    def activate(self) -> "PluginRuntime":
        for record in self.registry.list():
            if record.kind not in {"agent-backend", "policy-pack", "renderer"}:
                continue
            entry = record.manifest.entry.python if record.manifest.entry else None
            item = LoadedCodePlugin(
                plugin_id=record.id,
                kind=record.kind,
                source=record.source,
                entry=entry or "",
            )
            self.loaded.append(item)
            if record.source != "builtin" and not self.allow_code:
                item.error = "非 builtin 代码插件默认禁用；使用 --allow-code 或 allowCodePlugins=true"
                self.errors.append(f"{record.id}: {item.error}")
                continue
            if not entry:
                item.error = "缺少 entry.python"
                self.errors.append(f"{record.id}: {item.error}")
                continue
            try:
                module_name, _, attr = entry.partition(":")
                if not module_name or not attr:
                    raise PluginRuntimeError(f"entry.python 必须形如 module:function，收到 {entry!r}")
                module = importlib.import_module(module_name)
                register = getattr(module, attr)
                register(_Context(self, record))
                item.active = True
            except Exception as exc:
                item.error = str(exc)
                self.errors.append(f"{record.id}: {exc}")
        return self

    def require_ok(self) -> None:
        if self.errors:
            raise PluginRuntimeError("代码插件加载失败:\n" + "\n".join(self.errors))

    def create_backend(self, name: str, **kwargs: Any) -> AgentBackend:
        try:
            factory = self.backends[name]
        except KeyError as exc:
            raise PluginRuntimeError(f"未知 Agent backend: {name!r}；可用: {sorted(self.backends)}") from exc
        if callable(factory):
            return factory(**kwargs)
        return factory

    def get_policy(self, name: str = "default") -> TallyPolicy:
        try:
            return self.policies[name]
        except KeyError as exc:
            raise PluginRuntimeError(f"未知计票策略: {name!r}；可用: {sorted(self.policies)}") from exc

    def get_renderer(self, name: str = "markdown") -> Renderer:
        try:
            return self.renderers[name]
        except KeyError as exc:
            raise PluginRuntimeError(f"未知渲染器: {name!r}；可用: {sorted(self.renderers)}") from exc

    def describe(self) -> list[dict[str, Any]]:
        return [
            {
                "plugin_id": item.plugin_id,
                "kind": item.kind,
                "source": item.source,
                "entry": item.entry,
                "active": item.active,
                "error": item.error,
            }
            for item in self.loaded
        ]


def activate_plugins(allow_code: bool = False) -> PluginRuntime:
    runtime = PluginRuntime(allow_code=allow_code)
    runtime.activate()
    return runtime


__all__ = ["LoadedCodePlugin", "PluginRuntime", "PluginRuntimeError", "activate_plugins"]
