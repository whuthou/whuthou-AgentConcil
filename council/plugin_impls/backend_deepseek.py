from __future__ import annotations

from ..contracts import PluginContext


def register(ctx: PluginContext) -> None:
    from ..meeting_runner import DeepSeekBackend

    def factory(**kwargs):
        return DeepSeekBackend(**kwargs)

    ctx.register_agent_backend("deepseek", factory)
