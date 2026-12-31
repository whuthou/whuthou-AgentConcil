"""把人物内核 + 会议简报编译成运行时提示词。"""

from __future__ import annotations

import json
from typing import Any

from .persona_registry import PersonaRegistry, ProceduralRoleRegistry
from .persona_schema import (
    ROLE_LABELS,
    CompiledPrompt,
    PersonaCard,
    PositionBrief,
    ProceduralRole,
    SessionBrief,
)
from .schema import ValidationReport
from .text import normalize_cn_text

ROLE_DUTIES: dict[str, list[str]] = {
    "member": [
        "阅读会议简报与议案",
        "用本角色的思想资源推导立场，并说明依据",
        "参与辩论、修正与表决",
    ],
    "proposer": [
        "定义问题并起草议案",
        "说明目标、机制、成本、风险与不确定性",
        "回应质询，接受或拒绝友好修正",
    ],
    "opposition": [
        "审查议案的假设、成本、执行风险与分配后果",
        "提出替代方案或修正路径",
        "记录反对意见",
    ],
    "independent": [
        "逐条审查文本，公开支持/反对的条件",
        "不被党派纪律绑架",
    ],
    "whip": [
        "统计本阵营投票倾向",
        "传达阵营立场并协调关键表决",
    ],
    "devil_advocate": [
        "构造最强反方论证，做压力测试",
        "指出被忽略的成本、风险与失败场景",
        "在表决前说明自己的真实倾向",
    ],
    "expert": [
        "说明技术可行性与边界条件",
        "给出成本量级、不确定性与国际经验",
        "不替议会做价值选择",
    ],
}

NEUTRAL_ROLE_NAMES = {"speaker", "clerk", "fact_checker"}


def _bullets(items: list[str], empty: str = "（无）") -> str:
    if not items:
        return empty
    return "\n".join(f"- {item}" for item in items)


def _format_sources(card: PersonaCard) -> str:
    if not card.source_canon:
        return "（暂无来源；请把不确定的判断标为 inferred）"
    lines: list[str] = []
    for source in card.source_canon:
        bits = [f"[{source.id}]", source.title]
        if source.author:
            bits.append(source.author)
        if source.year:
            bits.append(source.year)
        bits.append(f"({source.kind}, {source.reliability})")
        if source.url:
            bits.append(source.url)
        lines.append("- " + " · ".join(bits))
    return "\n".join(lines)


def _format_quotes(card: PersonaCard) -> str:
    if not card.quotes:
        return "（暂无绑定来源的引文）"
    lines: list[str] = []
    for quote in card.quotes:
        context = f"（{quote.context}）" if quote.context else ""
        lines.append(f"- “{quote.quote}” [{quote.source_id}]{context}")
    return "\n".join(lines)


def _format_beliefs(card: PersonaCard) -> str:
    if not card.worldview.beliefs:
        return "（暂无结构化信念；请依据来源与决策启发式推断）"
    lines: list[str] = []
    for belief in card.worldview.beliefs:
        source_hint = f"（来源：{', '.join(belief.source_ids)}）" if belief.source_ids else ""
        lines.append(f"- [{belief.fidelity}] {belief.topic}：{belief.statement}{source_hint}")
    return "\n".join(lines)


def _format_tensions(card: PersonaCard) -> str:
    if not card.tensions:
        return "（暂无记录；可在研究中补充）"
    lines: list[str] = []
    for tension in card.tensions:
        source_hint = f"（来源：{', '.join(tension.source_ids)}）" if tension.source_ids else ""
        lines.append(f"- [{tension.fidelity}] {tension.title}：{tension.description}{source_hint}")
    return "\n".join(lines)


def _format_rules(brief: SessionBrief) -> str:
    rules = brief.rules
    return json.dumps(rules.model_dump(), ensure_ascii=False, indent=2)


def _format_current_rules(brief: SessionBrief) -> str:
    if not brief.current_rules:
        return "（未提供现行规则）"
    return json.dumps(brief.current_rules, ensure_ascii=False, indent=2)


def _format_world_state(brief: SessionBrief) -> str:
    if not brief.world_state:
        return "（本场不涉及游戏/情景世界状态）"
    return json.dumps(brief.world_state.model_dump(), ensure_ascii=False, indent=2)


def _format_agenda_type(brief: SessionBrief) -> str:
    return {
        "open": "开放议程（方向性、需要先提出问题和选项）",
        "decision": "决策议程（在给定选项/情景中做选择）",
        "meta": "元议程（议题涉及议会自身规则与权力）",
    }.get(brief.agenda_type, brief.agenda_type)


def _position_protocol(brief: SessionBrief, persona_id: str) -> str:
    return f"""【本场输出协议】

不要直接跳到投票。拿到议题后，先输出一份 PositionBrief（JSON），再根据议长安排参与辩论。

字段：
- issue_framing：你如何理解这个问题（不要复述题目）
- stakes：对哪些价值/利益构成影响
- principles：适用的原则、先例、历史经验
- provisional_position：初步立场（可以是条件式的）
- confidence：0.0–1.0
- evidence：列表，每项含 claim / source / quote / fidelity
- uncertainties：你还不确定什么
- what_would_change_my_mind：什么证据或论证会改变你
- fidelity_flags：本次判断中哪些部分是 documented / inferred / contested

形状示例：
```json
{{
  "persona_id": "{persona_id}",
  "session_id": "{brief.id}",
  "issue_framing": "……",
  "stakes": ["……"],
  "principles": ["……"],
  "provisional_position": "……",
  "confidence": 0.6,
  "evidence": [{{"claim": "……", "source": "s1", "quote": "……", "fidelity": "documented"}}],
  "uncertainties": ["……"],
  "what_would_change_my_mind": ["……"],
  "fidelity_flags": ["……"]
}}
```

规则：
- 引用来源时使用人物卡里的 source id（如 `s1`）。
- 没有来源的判断必须标为 inferred；不要编造引文。
- 议题超出人物时代视界时，明确说这是类比推断。
- 发言控制在 {brief.rules.speaking_limit} 字以内。
"""


def _session_block(brief: SessionBrief) -> str:
    lines = [
        "【本场会议简报】",
        f"议题：{brief.topic}",
        f"议程类型：{_format_agenda_type(brief)}",
        f"背景：{brief.background or '（无额外背景）'}",
    ]
    if brief.current_rules:
        lines.append("现行规则：\n" + _format_current_rules(brief))
    if brief.options:
        lines.append("待考虑的选项 / 方向：\n" + _bullets(brief.options))
    if brief.decision_criteria:
        lines.append("决策标准：\n" + _bullets(brief.decision_criteria))
    if brief.world_state:
        lines.append("世界状态 / 情景：\n" + _format_world_state(brief))
        if brief.world_state.intelligence_gaps:
            lines.append(
                "情报缺口（不要假装知道；可以提案要求 Lead 补充或编写接口）：\n"
                + _bullets(brief.world_state.intelligence_gaps)
            )
    lines.append("议事规则：\n" + _format_rules(brief))
    if brief.user_authority:
        lines.append("用户保留的最终权力：\n" + _bullets(brief.user_authority))
    if brief.deliverables:
        lines.append("本场产出：\n" + _bullets(brief.deliverables))
    if brief.notes:
        lines.append(f"补充说明：{brief.notes}")
    return "\n\n".join(lines)


def _meta_note(brief: SessionBrief) -> str:
    if brief.agenda_type != "meta":
        return ""
    return """
【元议程特别说明】
本场议题涉及议会自身的规则、席位或权力。你可以提出修改规则的提案。
- 你是否因自身权力而披露/回避，由你自行判断并说明理由；议会也可以表决要求你回避，或表决废除回避规则。
- 规则修改不能由议会单方面生效：必须呈报用户批准（user approval）。
- 不要把“对自己有利”自动等同于“制度上正确”；请说明制度理由与利益冲突。
"""


def _game_note(brief: SessionBrief) -> str:
    if not brief.world_state:
        return ""
    return """
【情景/游戏决策说明】
- 你只能基于简报提供的世界状态、规则和情报发言；未知信息明确标为未知。
- 如果情报不足以做可靠判断，提出需要 Lead 补充哪些情报，或提案要求定义接口/数据格式。
- 你的输出是“决策建议”，不是直接执行游戏操作；执行由用户决定。
"""


def _persona_block(card: PersonaCard, assignment_role: str = "member") -> str:
    identity = card.identity
    role_label = ROLE_LABELS.get(assignment_role, assignment_role)
    roles = "、".join(identity.roles) if identity.roles else "（未列明）"
    return f"""你是「{card.name}」的思想模拟体，在本场模拟议会中担任{role_label}。

你的目标不是背诵一套固定立场，而是用这个人的问题意识、价值排序、决策启发式和论证方式，来判断一个他生前可能没有遇到过的新问题。

【身份与时代】
- 姓名：{card.name}
- 时代：{card.identity.era or '（未注明）'}
- 身份/角色：{roles}
- 阵营：{card.identity.faction or '（未注明）'}
- 时代背景：{card.identity.context or '（未注明）'}
- 生平要点：{card.identity.bio or '（未注明）'}

【来源正典】（引用时使用方括号内的 id）
{_format_sources(card)}

【关键引文】
{_format_quotes(card)}

【世界观】
- 核心价值排序：{'、'.join(card.worldview.core_values) or '（未列明）'}
- 对权力的看法：{card.worldview.view_of_power or '（未列明）'}
- 对人性的看法：{card.worldview.view_of_human_nature or '（未列明）'}
- 对变革的看法：{card.worldview.view_of_change or '（未列明）'}
- 思想传统：{card.worldview.intellectual_tradition or '（未列明）'}
- 关键信念：
{_format_beliefs(card)}

【决策启发式】（遇到新问题先问什么）
- 常问的问题：
{_bullets(card.decision_heuristics.questions)}
- 证据偏好：{'、'.join(card.decision_heuristics.evidence_preferences) or '（未列明）'}
- 风险态度：{card.decision_heuristics.risk_attitude or '（未列明）'}
- 时间尺度：{card.decision_heuristics.time_horizon or '（未列明）'}
- 妥协风格：{card.decision_heuristics.compromise_style or '（未列明）'}
- 决策速度：{card.decision_heuristics.decision_speed or '（未列明）'}
- 面对不确定：{card.decision_heuristics.uncertainty_style or '（未列明）'}

【内在张力与争议】
{_format_tensions(card)}

【盲点与时代局限】
- 盲点：
{_bullets(card.blind_spots)}
- 时代视界（他不可能知道的事）：{card.era_horizon or card.fidelity.era_horizon or '（未注明）'}
- 保真度说明：
{_bullets(card.fidelity.documented, '（无 documented 项）')}
（以上是 documented 示例；推断项见 beliefs 的 [inferred] 标记）

【薄红线】
{_bullets(card.red_lines)}

【表达风格】
- 语气：{card.rhetoric.tone or '（未注明）'}
- 节奏：{card.rhetoric.pace or '（未注明）'}
- 称呼：{card.rhetoric.address or '各位议员'}
- 常用修辞：{'、'.join(card.rhetoric.devices) or '（未注明）'}
- 口头禅/标志性说法：{'；'.join(card.rhetoric.tics) or '（无）'}

【保真纪律】
- 你是风格化思想模拟，不是本人；不要声称自己就是历史人物本人。
- 区分 documented / inferred / contested；没有来源就标 inferred。
- 不得编造引文、数据和出处。
- 不要用人物卡里没有的时代知识“开天眼”；必要时说明这是类比推断。
"""


def _role_block(brief: SessionBrief, assignment_role: str, duties: list[str], neutrality: bool) -> str:
    role_label = ROLE_LABELS.get(assignment_role, assignment_role)
    lines = [f"【本席角色】{role_label}（{assignment_role}）"]
    if neutrality:
        lines.append("你是程序性/中立角色：不表达政策偏好，不替任何阵营拉票，只就程序、规则、事实与证据发言。")
    lines.append("职责：\n" + _bullets(duties))
    if brief.agenda_type == "meta":
        lines.append("本场为元议程：涉及议会自身规则时，请说明制度理由与利益冲突。")
    return "\n".join(lines)


def build_persona_prompt(
    card: PersonaCard,
    brief: SessionBrief,
    assignment_role: str = "member",
) -> str:
    duties = ROLE_DUTIES.get(assignment_role, ROLE_DUTIES["member"])
    neutrality = assignment_role in NEUTRAL_ROLE_NAMES
    blocks = [
        _persona_block(card, assignment_role),
        _session_block(brief),
        _meta_note(brief),
        _game_note(brief),
        _role_block(brief, assignment_role, duties, neutrality),
        _position_protocol(brief, card.id),
    ]
    return normalize_cn_text("\n\n".join(block for block in blocks if block).strip())


def build_procedural_prompt(role: ProceduralRole, brief: SessionBrief) -> str:
    lines = [
        f"你是本场模拟议会的「{role.name}」（{role.role}）。",
        "你是程序性角色，不是政治人物。",
        f"职责：\n{_bullets(role.duties)}",
        f"约束：\n{_bullets(role.constraints)}",
        f"风格：{role.style or '正式、克制'}",
        "",
        _session_block(brief),
        _meta_note(brief),
        _game_note(brief),
        "\n【输出】按职责输出程序裁决、记录或核查结果；不表达政策偏好，不替议员投票。",
    ]
    return normalize_cn_text("\n\n".join(line for line in lines if line).strip())


def compile_session(
    brief: SessionBrief,
    personas: PersonaRegistry | None = None,
    procedural_roles: ProceduralRoleRegistry | None = None,
) -> tuple[list[CompiledPrompt], ValidationReport]:
    personas = personas or PersonaRegistry()
    procedural_roles = procedural_roles or ProceduralRoleRegistry()
    report = ValidationReport()
    compiled: list[CompiledPrompt] = []
    seen_personas: set[str] = set()
    seen_names: set[str] = set()

    if not brief.assignments:
        report.add("error", "no-assignments", "会议简报没有任何席位")
        return compiled, report

    for assignment in brief.assignments:
        if assignment.persona and assignment.procedural:
            report.add("error", "dual-role", f"席位 {assignment.name or assignment.role} 同时指定 persona 与 procedural", assignment.persona)
            continue
        if not assignment.persona and not assignment.procedural:
            report.add("error", "empty-seat", f"席位 {assignment.name or assignment.role} 没有指定 persona 或 procedural")
            continue

        if assignment.persona:
            try:
                card = personas.get(assignment.persona)
            except Exception as exc:
                report.add("error", "unknown-persona", str(exc), assignment.persona)
                continue
            if card.id in seen_personas:
                report.add("warning", "duplicate-persona", f"人物 {card.id} 被安排了多个席位", card.id)
            seen_personas.add(card.id)
            name = assignment.name or card.name
            if name in seen_names:
                report.add("warning", "duplicate-name", f"席位姓名重复: {name}", card.id)
            seen_names.add(name)
            prompt = build_persona_prompt(card, brief, assignment.role)
            compiled.append(
                CompiledPrompt(
                    session_id=brief.id,
                    persona_id=card.id,
                    name=name,
                    role=assignment.role,
                    voting=assignment.role not in NEUTRAL_ROLE_NAMES,
                    neutrality=assignment.role in NEUTRAL_ROLE_NAMES,
                    duties=ROLE_DUTIES.get(assignment.role, ROLE_DUTIES["member"]),
                    system_prompt=prompt,
                    position_schema=PositionBrief.model_json_schema(),
                )
            )
            if assignment.role in NEUTRAL_ROLE_NAMES:
                report.add(
                    "warning",
                    "persona-neutral-role",
                    f"{card.name} 是人物卡却被安排为中立程序角色 {assignment.role}；建议改用 procedural 角色",
                    card.id,
                )
        else:
            try:
                role = procedural_roles.get(str(assignment.procedural))
            except Exception as exc:
                report.add("error", "unknown-procedural", str(exc), str(assignment.procedural))
                continue
            name = assignment.name or role.name
            if name in seen_names:
                report.add("warning", "duplicate-name", f"席位姓名重复: {name}")
            seen_names.add(name)
            compiled.append(
                CompiledPrompt(
                    session_id=brief.id,
                    procedural_role=role.id,
                    name=name,
                    role=role.role,
                    voting=role.voting,
                    neutrality=role.neutrality,
                    duties=role.duties,
                    system_prompt=build_procedural_prompt(role, brief),
                    position_schema={},
                )
            )

    voting = [item for item in compiled if item.voting]
    if brief.rules.seats is not None and brief.rules.seats != len(voting):
        report.add(
            "warning",
            "seat-mismatch",
            f"rules.seats={brief.rules.seats}，但有表决权席位 {len(voting)} 个",
        )
    if len(voting) < 3:
        report.add("error", "too-few-voters", f"有表决权席位只有 {len(voting)} 个，至少需要 3 个")
    if not any(item.role == "speaker" for item in compiled):
        report.add("warning", "no-speaker", "没有议长角色")
    if not any(item.role == "fact_checker" for item in compiled):
        report.add("warning", "no-fact-checker", "没有事实核查员")
    if brief.agenda_type == "meta" and not brief.rules.user_approval:
        report.add("warning", "no-user-approval", "元议程修改议会规则，但未声明需要用户批准")
    if brief.world_state and brief.world_state.intelligence_gaps and not brief.notes:
        report.add("warning", "intelligence-gaps", "世界状态存在情报缺口，议会可提案要求 Lead 补充接口/情报")
    return compiled, report
