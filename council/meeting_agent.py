"""Agent 接入层：把会议状态编译成“成员计划”提示词，并解析严格 JSON。

这一层不直接调用模型；Lead 可以把 prompt 发给 subagent/workflow，
再把返回的 JSON 通过 `meeting act` 写回引擎。
"""

from __future__ import annotations

import json
import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .meeting_schema import MeetingState, ScenarioAction, VoteChoice
from .persona_schema import PersonaCard
from .text import normalize_cn_text


class PlanAmendment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    clause_index: int
    text: str
    reason: str = ""


class MemberPlan(BaseModel):
    """一个成员对本场会议的计划：发言、是否推动终止辩论、修正案、各轮投票。"""

    model_config = ConfigDict(extra="forbid")

    opening_statement: str = ""
    move_close_debate: bool = False
    amendment: PlanAmendment | None = None
    votes: dict[str, VoteChoice] = Field(default_factory=dict)
    final_statement: str = ""

    def vote(self, key: str, default: VoteChoice = "abstain") -> VoteChoice:
        return self.votes.get(key, default)


class AgentActionError(ValueError):
    """Agent 输出不是合法动作。"""


def _persona_summary(persona: PersonaCard | None) -> str:
    if persona is None:
        return "（无人物内核；按独立议员行事，依据会议材料与常识判断）"
    lines = [
        f"姓名：{persona.name}",
        f"身份：{persona.identity.context or persona.identity.bio or '（未注明）'}",
        f"核心价值：{'、'.join(persona.worldview.core_values) or '（未注明）'}",
        "决策启发式：",
    ]
    for question in persona.decision_heuristics.questions[:5]:
        lines.append(f"- {question}")
    if persona.red_lines:
        lines.append("红线：" + "；".join(persona.red_lines[:3]))
    lines.append(f"时代视界：{persona.era_horizon or '（未注明）'}")
    return "\n".join(lines)


def _recent_speeches(state: MeetingState, limit: int = 6) -> list[str]:
    rows: list[str] = []
    for event in state.events:
        if event.type == "speech":
            actor = event.actor_id or "?"
            rows.append(f"- {actor}: {event.payload.get('text', '')}")
    return rows[-limit:]


def _stage_task(state: MeetingState) -> str:
    stage = state.parliament.chamber(state.chamber_id).stages[state.stage_index]  # type: ignore[union-attr]
    mapping = {
        "call_to_order": "会议刚开始，议长需要确认法定人数并进入议程。",
        "agenda": "需要通过本场议程。",
        "general_debate": "进行一般性辩论：表明立场、提出理由、回应他人。",
        "plenary_debate": "进入全会辩论：可以提出修正案、推动终止辩论。",
        "amendment_vote": "对修正案进行表决。",
        "final_vote": "对最终草案进行表决。",
        "archive": "会议结束，归档。",
    }
    return mapping.get(stage.id, f"当前阶段：{stage.label}")


def build_member_plan_prompt(
    state: MeetingState,
    participant_id: str,
    persona: PersonaCard | None = None,
) -> str:
    participant = next((item for item in state.participants if item.id == participant_id), None)
    if participant is None:
        raise AgentActionError(f"未知参与者: {participant_id}")
    chamber = state.parliament.chamber(state.chamber_id)
    if chamber is None:
        raise AgentActionError(f"未知议事厅: {state.chamber_id}")
    role = next((item for item in chamber.roles if item.id == participant.role_id), None)
    role_title = role.title if role else participant.role_id
    voting = participant.voting if participant.voting is not None else (role.voting if role else True)

    draft_lines = [f"{index + 1}. {clause}" for index, clause in enumerate(state.draft.clauses)]
    speeches = _recent_speeches(state)
    lines = [
        f"你是「{participant.name}」，本场议会中的{role_title}（{participant.role_id}）。",
        "",
        "【人物内核】",
        _persona_summary(persona),
        "",
        "【本场会议】",
        f"议题：{state.topic}",
        f"背景：{state.background or '（无额外背景）'}",
        f"当前阶段：{state.stage_id}",
        _stage_task(state),
        f"你的表决权：{'有' if voting else '无'}",
        "",
        "【当前草案】",
        f"{state.draft.title}（v{state.draft.version}，hash {state.draft.version_hash()}）",
        *draft_lines,
        "",
        "【最近发言】",
        *(speeches or ["- （暂无）"]),
        "",
        "【你的任务】",
        "只输出一个 JSON 对象，不要输出 Markdown 代码块以外的解释。字段：",
        "{",
        '  "opening_statement": "你在一般性辩论中要说的话，控制在 200 字内；如果本轮不需要发言可为空",',
        '  "move_close_debate": true/false,  // 你是否主张尽快终止辩论进入表决',
        '  "amendment": {"clause_index": 1, "text": "修正后的条款文本", "reason": "理由"} 或 null,',
        '  "votes": {"close_debate": "aye|nay|abstain", "amendment": "...", "final": "..."},',
        '  "final_statement": "最终表决前的一句话立场"',
        "}",
        "",
        "要求：",
        "- 只代表本角色；引用事实时说明依据，不确定就说不确定。",
        "- 若没有表决权，votes 可以留空。",
        "- 修正案只改一条；clause_index 从 0 开始，必须落在现有条款范围内。",
        "- 输出必须是合法 JSON；不要在 JSON 外写其他内容。",
    ]
    return normalize_cn_text("\n".join(lines).strip())


def extract_json_object(text: str) -> dict[str, Any]:
    """从模型输出中提取第一个 JSON 对象。"""
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.S)
    candidate = fenced.group(1) if fenced else None
    if candidate is None:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise AgentActionError("输出中没有找到 JSON 对象")
        candidate = text[start : end + 1]
    try:
        data = json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise AgentActionError(f"JSON 解析失败: {exc}") from exc
    if not isinstance(data, dict):
        raise AgentActionError("JSON 顶层必须是 object")
    return data


def parse_member_plan(text: str) -> MemberPlan:
    data = extract_json_object(text)
    try:
        return MemberPlan.model_validate(data)
    except ValidationError as exc:
        raise AgentActionError(f"MemberPlan 校验失败: {exc}") from exc


def parse_scenario_action(text: str) -> ScenarioAction:
    data = extract_json_object(text)
    try:
        return ScenarioAction.model_validate(data)
    except ValidationError as exc:
        raise AgentActionError(f"ScenarioAction 校验失败: {exc}") from exc


def plan_actions(
    plan: MemberPlan,
    participant_id: str,
) -> list[ScenarioAction]:
    """把成员计划展开为可依次执行的 speak/amend/move 动作（投票由编排器按阶段插入）。"""
    actions: list[ScenarioAction] = []
    if plan.opening_statement.strip():
        actions.append(ScenarioAction(action="speak", actor=participant_id, text=plan.opening_statement.strip()))
    if plan.amendment:
        actions.append(
            ScenarioAction(
                action="amend",
                actor=participant_id,
                clause_index=plan.amendment.clause_index,
                text=plan.amendment.text,
                reason=plan.amendment.reason,
            )
        )
    if plan.move_close_debate:
        actions.append(ScenarioAction(action="move", actor=participant_id, motion="close_debate", reason=plan.final_statement))
    return actions


def _allowed_action_lines(state: MeetingState, participant_id: str, voting: bool, role_kind: str) -> list[str]:
    stage = state.parliament.chamber(state.chamber_id).stages[state.stage_index]  # type: ignore[union-attr]
    lines: list[str] = []
    if stage.id == "call_to_order" and role_kind == "presiding":
        lines.append('{"action":"open"}  # 确认法定人数并进入议程')
    if stage.id == "agenda" and role_kind == "presiding":
        lines.append('{"action":"adopt_agenda"}  # 通过议程')
    if stage.kind in {"debate", "review"}:
        lines.append('{"action":"speak","text":"...","reason":"..."}  # 发言')
        if "close_debate" in stage.allowed_motions:
            lines.append('{"action":"move","motion":"close_debate","reason":"..."}  # 动议终止辩论')
        if stage.id in {"plenary_debate", "committee_drafting"}:
            lines.append('{"action":"amend","clause_index":1,"text":"修正后的条款","reason":"理由"}  # 提修正案')
        lines.append('{"action":"move","motion":"request_information","text":"需要补充的情报" }  # 请求情报（可选）')
    pending_motions = [motion for motion in state.motions if motion.status == "proposed"]
    if pending_motions:
        if voting:
            lines.append('{"action":"vote","target_type":"motion","choice":"aye|nay|abstain"}  # 对当前动议投票')
        if role_kind in {"presiding", "secretariat"}:
            lines.append('{"action":"close_vote","target_type":"motion"}  # 主席/书记收票')
    if stage.id == "amendment_vote":
        if voting:
            lines.append('{"action":"vote","target_type":"amendment","choice":"aye|nay|abstain"}')
        if role_kind in {"presiding", "secretariat"}:
            lines.append('{"action":"close_vote","target_type":"amendment"}  # 书记/主席收票')
    if stage.id == "final_vote":
        if voting:
            lines.append('{"action":"vote","target_type":"draft","choice":"aye|nay|abstain"}')
        if role_kind in {"presiding", "secretariat"}:
            lines.append('{"action":"close_vote","target_type":"draft"}  # 书记/主席收票')
    if stage.id == "archive" and role_kind in {"presiding", "secretariat"}:
        lines.append('{"action":"archive"}  # 归档')
    if not lines:
        lines.append("（当前阶段没有你应执行的动作；等待主席/书记推进）")
    return lines


def build_action_prompt(
    state: MeetingState,
    participant_id: str,
    persona: PersonaCard | None = None,
) -> str:
    """逐阶段动作提示词：一次只让一个 Agent 输出一个 ScenarioAction。"""
    participant = next((item for item in state.participants if item.id == participant_id), None)
    if participant is None:
        raise AgentActionError(f"未知参与者: {participant_id}")
    chamber = state.parliament.chamber(state.chamber_id)
    if chamber is None:
        raise AgentActionError(f"未知议事厅: {state.chamber_id}")
    role = next((item for item in chamber.roles if item.id == participant.role_id), None)
    role_title = role.title if role else participant.role_id
    role_kind = role.kind if role else "member"
    voting = participant.voting if participant.voting is not None else (role.voting if role else True)
    stage = chamber.stages[state.stage_index]
    pending_motions = [motion for motion in state.motions if motion.status == "proposed"]
    pending_amendments = [amendment for amendment in state.amendments if amendment.status == "proposed"]
    pending_lines: list[str] = []
    for motion in pending_motions:
        pending_lines.append(f"- 待表决动议 `{motion.id}`：{motion.type}（由 {motion.actor_id} 提出）")
    for amendment in pending_amendments:
        pending_lines.append(
            f"- 待表决修正案 `{amendment.id}`：第 {amendment.clause_index + 1} 条，由 {amendment.author_id} 提出"
        )
    if stage.id == "final_vote":
        pending_lines.append(f"- 待表决草案：{state.draft.title} v{state.draft.version}（hash {state.draft.version_hash()}）")

    lines = [
        f"你是「{participant.name}」，本场议会中的{role_title}（{participant.role_id}）。",
        "",
        "【人物内核】",
        _persona_summary(persona),
        "",
        "【本场会议】",
        f"议题：{state.topic}",
        f"当前阶段：{stage.id}（{stage.label}）",
        _stage_task(state),
        f"你的表决权：{'有' if voting else '无'}",
        f"当前草案：{state.draft.title} v{state.draft.version}（hash {state.draft.version_hash()}）",
        "条款：",
        *[f"{index + 1}. {clause}" for index, clause in enumerate(state.draft.clauses)],
        "",
        "【最近发言】",
        *(_recent_speeches(state) or ["- （暂无）"]),
        "",
        "【待表决对象】",
        *(pending_lines or ["- （当前没有待表决对象）"]),
        "",
        "【当前阶段允许你执行的动作】",
        *_allowed_action_lines(state, participant_id, voting, role_kind),
        "",
        "【输出要求】",
        "只输出一个 JSON 对象（ScenarioAction），不要输出解释；必须包含 action 和 actor。",
        '示例：{"action":"vote","actor":"' + participant_id + '","choice":"aye"}',
        "禁止编造没有依据的事实；不确定就说不确定。",
    ]
    return normalize_cn_text("\n".join(lines).strip())


__all__ = [
    "AgentActionError",
    "MemberPlan",
    "PlanAmendment",
    "build_action_prompt",
    "build_member_plan_prompt",
    "extract_json_object",
    "parse_member_plan",
    "parse_scenario_action",
    "plan_actions",
]
