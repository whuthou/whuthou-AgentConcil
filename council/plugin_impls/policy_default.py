from __future__ import annotations

from ..contracts import PluginContext
from ..tally import DefaultTallyPolicy


def register(ctx: PluginContext) -> None:
    ctx.register_tally_policy("default", DefaultTallyPolicy())
