from __future__ import annotations

from ..contracts import PluginContext
from ..meeting_minutes import render_minutes_md
from ..meeting_schema import MeetingState


class MarkdownRenderer:
    name = "markdown"

    def render_minutes(self, state: MeetingState) -> str:
        return render_minutes_md(state)


def register(ctx: PluginContext) -> None:
    ctx.register_renderer("markdown", MarkdownRenderer())
