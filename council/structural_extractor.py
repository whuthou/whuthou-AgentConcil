"""从 meta 会议结果自动抽取 StructuralResolution。

这里只做“抽取 + 校验”，不做应用。实际应用仍由 ResolutionExecutor + 用户批准完成。
"""

from __future__ import annotations

import json

from .advisory import _extract_json
from .meeting_schema import MeetingState
from .parliament_schema import ParliamentConfig
from .structural_executor import ResolutionExecutor
from .structural_schema import StructuralChange, StructuralResolution


class StructuralExtractionError(ValueError):
    """无法从会议结果抽取合法的结构决议。"""


def _prompt(state: MeetingState, parliament: ParliamentConfig) -> str:
    chambers = "\n".join(
        f"- {chamber.id}: roles={[role.id for role in chamber.roles]}; seats={chamber.seats.model_dump()}"
        for chamber in parliament.chambers
    )
    clauses = "\n".join(f"{index + 1}. {clause}" for index, clause in enumerate(state.draft.clauses))
    result = state.result
    result_text = result.model_dump_json() if result else "（无结果）"
    return (
        "你是议会书记，负责把 meta 议程的最终草案转换为结构化结构决议。\n"
        "只输出 JSON，不要解释。\n\n"
        f"【议会】\n{parliament.id}\n{chambers}\n\n"
        f"【最终草案】v{state.draft.version} hash={state.draft.version_hash()}\n{clauses}\n\n"
        f"【表决结果】\n{result_text}\n\n"
        "【允许的 target / operation】\n"
        '- target="chamber.roles"（只有一个议事厅时可省略 id；否则用 chamber.<id>.roles），'
        'operation="add"/"remove"/"replace"，value 为 RoleConfig：'
        '{"id":"fact_checker","title":"事实核查员","kind":"verification","count":1,"voting":false,"neutrality":true,"duties":["..."]}\n'
        '- target="chamber.seats" operation="set" value 为 SeatConfig\n'
        '- target="chamber.voting" operation="set" value 为 VotingConfig\n'
        '- target="chamber.stages" operation="set"/"add"/"remove"\n'
        '- target="track.<id>.agenda_types" operation="add"/"remove" value 为议程类型\n'
        '- target="userAuthority.finalApproval" operation="assert" value=true\n\n'
        "【硬性规则】\n"
        "1. 只提取最终草案明确要求的结构变化；没有对应 target 的文字不要编造。\n"
        "2. 绝不能关闭用户最终批准权；不要在 value 中写 userAuthority.finalApproval=false。\n"
        "3. 结构变更必须 requires_user_approval=true。\n"
        "4. 至少包含一条实际结构变更（如新增 fact_checker 角色）。\n"
        "5. 只输出：\n"
        '{"resolution_id":"struct-...","title":"...","changes":[{"target":"...","operation":"...","value":...,"rationale":"..."}],'
        '"requires_user_approval":true,"votes":{"aye":1,"nay":0,"abstain":0},"dissent":[],"source_session":"...","notes":"..."}'
    )


def extract_structural_resolution(
    state: MeetingState,
    parliament: ParliamentConfig,
    backend,
    max_attempts: int = 2,
) -> StructuralResolution:
    if not state.agenda or state.agenda[0].kind != "meta":
        raise StructuralExtractionError("只有 meta 议程的会议才能抽取结构决议")
    if state.phase != "completed" or not state.result or state.result.outcome != "adopted":
        raise StructuralExtractionError("会议必须已完成且草案已通过，才能抽取结构决议")

    prompt = _prompt(state, parliament)
    executor = ResolutionExecutor()
    last_error = ""
    for attempt in range(max_attempts):
        raw = backend.complete(prompt if attempt == 0 else prompt + f"\n\n上一次输出不可用：{last_error}\n请只输出合法 JSON。")
        try:
            data = _extract_json(raw)
            data.setdefault("resolution_id", f"struct-{state.session_id}-v{state.draft.version}")
            data.setdefault("title", state.topic)
            data.setdefault("requires_user_approval", True)
            data.setdefault("votes", {"aye": state.result.yes, "nay": state.result.no, "abstain": state.result.abstain})
            data.setdefault("draft_version", state.draft.version)
            data.setdefault("draft_hash", state.draft.version_hash())
            data.setdefault("source_session", state.session_id)
            data.setdefault("notes", "从 meta 会议最终草案自动抽取；需用户批准后才能应用。")
            resolution = StructuralResolution.model_validate(data)
        except Exception as exc:
            last_error = f"JSON/模型校验失败: {exc}"
            continue
        if not resolution.changes:
            last_error = "没有提取到任何结构变化"
            continue
        if not any(change.target == "userAuthority.finalApproval" for change in resolution.changes):
            resolution.changes.append(
                StructuralChange(
                    target="userAuthority.finalApproval",
                    operation="assert",
                    value=True,
                    rationale="结构变更必须经用户批准（系统硬性约束）",
                )
            )
        problems = executor.validate(resolution, parliament)
        if problems:
            last_error = "结构决议校验失败: " + "；".join(problems)
            continue
        return resolution
    raise StructuralExtractionError(f"无法抽取合法结构决议: {last_error}")
