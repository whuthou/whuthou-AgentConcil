"""把 MeetingBrief 转成会议场景。"""

from __future__ import annotations

import re

from .brief_schema import MeetingBrief
from .meeting_schema import AgendaItem, Draft, MeetingScenario, MultiChamberScenario


def split_draft(text: str) -> list[str]:
    clauses: list[str] = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r"^\s*(?:\d+[.、)]|[-*])\s*", "", line)
        if line:
            clauses.append(line)
    return clauses


def brief_draft_source(brief: MeetingBrief) -> str:
    return "user_draft" if split_draft(brief.draft) else "brief_fallback"


def compose_brief_clauses(brief: MeetingBrief) -> list[str]:
    clauses = split_draft(brief.draft)
    if clauses:
        return clauses
    question = brief.question.strip() or brief.topic.strip()
    clauses = [f"就「{question}」作出决定，并说明依据。"]
    if brief.direction.strip():
        clauses.append(f"议会应围绕以下方向形成方案：{brief.direction.strip()}")
    if brief.constraints:
        clauses.append("方案须满足以下约束：" + "；".join(brief.constraints))
    if brief.red_lines:
        clauses.append("方案不得触碰以下红线：" + "；".join(brief.red_lines))
    clauses.append("方案须明确执行条件、评估方式与复审或退出机制。")
    return clauses


def compose_brief_background(brief: MeetingBrief) -> str:
    parts: list[str] = []
    if brief.background.strip():
        parts.append(brief.background.strip())
    if brief.direction.strip():
        parts.append(f"议会工作方向：{brief.direction.strip()}")
    if brief.position.strip():
        parts.append(f"用户初步意见：{brief.position.strip()}")
    if brief.constraints:
        parts.append("约束：" + "；".join(brief.constraints))
    if brief.red_lines:
        parts.append("红线：" + "；".join(brief.red_lines))
    return "\n\n".join(parts) if parts else f"用户议题：{brief.topic}"


def apply_brief(
    template: MeetingScenario | MultiChamberScenario,
    brief: MeetingBrief,
) -> MeetingScenario | MultiChamberScenario:
    scenario = template.model_copy(deep=True)
    scenario.topic = brief.topic
    scenario.background = compose_brief_background(brief)
    question = brief.question.strip() or brief.topic
    if scenario.agenda:
        first = scenario.agenda[0]
        scenario.agenda[0] = AgendaItem(
            id=first.id,
            title=brief.topic,
            description=question,
            kind=first.kind,
        )
    else:
        scenario.agenda = [
            AgendaItem(id="a1", title=brief.topic, description=question, kind="decision")
        ]
    scenario.draft = Draft(
        title=f"{brief.topic}草案",
        clauses=compose_brief_clauses(brief),
    )
    suffix = (
        f"draft_source={brief_draft_source(brief)}；"
        f"desired_output={brief.desired_output}；structure={brief.structure or 'template'}"
    )
    scenario.notes = (scenario.notes + "\n" if scenario.notes else "") + suffix
    return scenario


__all__ = [
    "apply_brief",
    "brief_draft_source",
    "compose_brief_background",
    "compose_brief_clauses",
    "split_draft",
]
