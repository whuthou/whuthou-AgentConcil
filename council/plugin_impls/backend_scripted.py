from __future__ import annotations

import json

from ..contracts import PluginContext


def _responder(prompt: str) -> str:
    if "只输出一个动作：speak" in prompt:
        return json.dumps(
            {"action": "speak", "actor": "x", "text": "我支持有期限、可评估的试点，并关注执行条件。"},
            ensure_ascii=False,
        )
    if "只输出一个动作：move" in prompt:
        return json.dumps(
            {"action": "move", "actor": "x", "motion": "close_debate", "reason": "进入表决"},
            ensure_ascii=False,
        )
    if "只输出一个动作：amend" in prompt:
        return json.dumps(
            {
                "action": "amend",
                "actor": "x",
                "clause_index": 0,
                "text": "试点结束前提交公开评估报告；未达门槛则自动退出；续办须重新表决。",
                "reason": "增加可核验的退出条件。",
            },
            ensure_ascii=False,
        )
    if "只输出一个动作：vote" in prompt:
        target_type = "amendment"
        if "target_type 必须是 draft" in prompt:
            target_type = "draft"
        elif "target_type 必须是 motion" in prompt:
            target_type = "motion"
        return json.dumps(
            {"action": "vote", "actor": "x", "target_type": target_type, "choice": "aye"},
            ensure_ascii=False,
        )
    return json.dumps({"action": "speak", "actor": "x", "text": "继续。"}, ensure_ascii=False)


class ScriptedBackend:
    def complete(self, prompt: str) -> str:
        return _responder(prompt)


def register(ctx: PluginContext) -> None:
    from ..meeting_runner import CallableBackend

    def factory(responder=None, **kwargs):
        if responder is not None:
            return CallableBackend(responder)
        return ScriptedBackend()

    ctx.register_agent_backend("scripted", factory)
