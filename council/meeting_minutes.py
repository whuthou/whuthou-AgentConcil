"""会议纪要渲染与 run 目录写入。"""

from __future__ import annotations

import json
from pathlib import Path

from .meeting_schema import MeetingState
from .text import normalize_cn_text


def render_minutes_md(state: MeetingState) -> str:
    result = state.result
    lines = [
        f"# {state.topic}",
        "",
        f"> session: `{state.session_id}` · parliament: `{state.parliament.id}` · "
        f"chamber: `{state.chamber_id}` · track: `{state.track_id}` · phase: `{state.phase}`",
        "",
    ]
    if state.background:
        lines += [state.background, ""]

    lines += ["## 参与者", "", "| 姓名 | 角色 | 表决权 | 中立 |", "|---|---|---|---|"]
    for participant in state.participants:
        role = next((role for role in state.parliament.chamber(state.chamber_id).roles if role.id == participant.role_id), None)  # type: ignore[union-attr]
        voting = participant.voting if participant.voting is not None else (role.voting if role else False)
        neutral = participant.neutrality if participant.neutrality is not None else (role.neutrality if role else False)
        lines.append(f"| {participant.name} | {role.title if role else participant.role_id} | {'✓' if voting else '—'} | {'✓' if neutral else '—'} |")
    lines.append("")

    lines += ["## 议程", ""]
    for item in state.agenda:
        lines.append(f"- **{item.title}**（{item.kind}）：{item.description}")
    lines.append("")

    lines += ["## 草案", "", f"### {state.draft.title}（v{state.draft.version}）", ""]
    for index, clause in enumerate(state.draft.clauses):
        lines.append(f"{index + 1}. {clause}")
    lines.append(f"\n版本哈希：`{state.draft.version_hash()}`")
    lines.append("")

    lines += ["## 时间线", "", "| # | 事件 | 参与者 | 内容 |", "|---|---|---|---|"]
    for event in state.events:
        actor = event.actor_id or ""
        payload = event.payload
        detail = (
            payload.get("text")
            or payload.get("title")
            or payload.get("stage")
            or payload.get("choice")
            or payload.get("decision")
            or payload.get("outcome")
            or ""
        )
        if not detail and payload:
            detail = ", ".join(f"{key}={value}" for key, value in payload.items() if key not in {"draft", "choices"})
        detail = str(detail).replace("\n", " ")
        if len(detail) > 120:
            detail = detail[:117] + "..."
        lines.append(f"| {event.seq} | {event.type} | {actor} | {detail} |")
    lines.append("")

    lines += ["## 表决", ""]
    if not state.votes:
        lines.append("无表决。")
    else:
        lines += ["| id | 对象 | 规则 | 赞成 | 反对 | 弃权 | 法定人数 | 否决 | 结果 |", "|---|---|---|---:|---:|---:|---|---|---|"]
        for vote in state.votes:
            quorum = "✓" if vote.quorum_met else "✗"
            veto = "✓" if vote.vetoed else "—"
            lines.append(
                f"| {vote.id} | {vote.target_type}:{vote.target_id} | {vote.rule}/{vote.denominator} | "
                f"{vote.yes} | {vote.no} | {vote.abstain} | {quorum} | {veto} | {'通过' if vote.passed else '未通过'} |"
            )
    lines.append("")

    if state.amendments:
        lines += ["## 修正案", "", "| id | 条款 | 操作 | 结果 |", "|---|---|---|---|"]
        for amendment in state.amendments:
            lines.append(f"| {amendment.id} | {amendment.clause_index + 1} | {amendment.operation} | {amendment.status} |")
        lines.append("")

    if result:
        lines += [
            "## 结果",
            "",
            f"- 结果：**{result.outcome}**",
            f"- 草案版本：v{result.draft_version}（`{result.draft_hash}`）",
            f"- 票数：赞成 {result.yes} / 反对 {result.no} / 弃权 {result.abstain}",
            f"- 需要用户批准：{'是' if result.requires_user_approval else '否'}",
        ]
        if result.reason:
            lines.append(f"- 说明：{result.reason}")
        lines.append("")
    if state.user_decision:
        lines += [
            "## 用户决定",
            "",
            f"- 决定：**{state.user_decision.decision}**",
            f"- 理由：{state.user_decision.reason or '（未提供）'}",
            "",
        ]
    return normalize_cn_text("\n".join(lines).strip() + "\n")


def write_run(
    out_dir: Path | str,
    state: MeetingState,
    renderer: object | None = None,
) -> dict[str, str]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    state_path = out / "state.json"
    events_path = out / "events.jsonl"
    minutes_path = out / "minutes.md"

    state_path.write_text(
        json.dumps(state.model_dump(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    events_path.write_text(
        "\n".join(json.dumps(event.model_dump(), ensure_ascii=False) for event in state.events) + "\n",
        encoding="utf-8",
    )
    if renderer is not None and hasattr(renderer, "render_minutes"):
        minutes = renderer.render_minutes(state)  # type: ignore[attr-defined]
    else:
        minutes = render_minutes_md(state)
    minutes_path.write_text(minutes, encoding="utf-8")
    return {"out_dir": str(out), "state": str(state_path), "events": str(events_path), "minutes": str(minutes_path)}
