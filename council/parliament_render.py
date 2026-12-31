"""议会配置的 Markdown 渲染与差异展示。"""

from __future__ import annotations

from .parliament_schema import ParliamentConfig, ParliamentDiff
from .text import normalize_cn_text


def _seat_text(chamber) -> str:
    seats = chamber.seats
    if seats.mode == "all_members":
        return "全体议员"
    bits = [f"{seats.total} 席"]
    if seats.permanent:
        bits.append(f"{seats.permanent} 常任")
    if seats.elected:
        bits.append(f"{seats.elected} 选举")
    if seats.observers:
        bits.append(f"{seats.observers} 观察员")
    return " + ".join(bits)


def _vote_text(rule) -> str:
    if rule.threshold == "custom":
        base = f"custom {rule.value:.0%}"
    else:
        base = rule.threshold
    bits = [base, rule.denominator]
    if rule.veto and rule.veto.enabled:
        bits.append("veto: " + ",".join(rule.veto.holders))
    return " / ".join(bits)


def render_parliament_md(config: ParliamentConfig) -> str:
    lines = [
        f"# {config.name}",
        "",
        f"> id: `{config.id}` · version: `{config.version}` · source: `{config.provenance.source}`",
        "",
    ]
    if config.description:
        lines += [config.description, ""]

    lines += ["## 议事厅", "", "| id | 类型 | 席位 | 法定人数 | 角色 | 程序门槛 | 实质门槛 |", "|---|---|---|---|---|---|---|"]
    for chamber in config.chambers:
        roles = "、".join(f"{role.title}×{role.count}" for role in chamber.roles)
        lines.append(
            f"| `{chamber.id}` | {chamber.kind} | {_seat_text(chamber)} | {chamber.quorum:.0%} | {roles} | "
            f"{_vote_text(chamber.voting.procedural)} | {_vote_text(chamber.voting.substantive)} |"
        )
    lines.append("")

    lines += ["## 轨道", "", "| id | 议程类型 | 议事厅顺序 | 用户批准 |", "|---|---|---|---|"]
    for track in config.tracks:
        lines.append(
            f"| `{track.id}` | {'、'.join(track.agenda_types)} | {' → '.join(track.chambers)} | "
            f"{'是' if track.user_approval else '否'} |"
        )
    lines.append("")

    lines += ["## 动议", ""]
    for chamber in config.chambers:
        lines.append(f"### {chamber.name}（`{chamber.id}`）")
        lines.append("")
        lines.append("| 动议 | 类型 | 优先级 | 可辩论 |")
        lines.append("|---|---|---|---|")
        for motion in sorted(chamber.motions, key=lambda item: -item.precedence):
            lines.append(f"| {motion.label}（`{motion.id}`） | {motion.kind} | {motion.precedence} | {'是' if motion.debatable else '否'} |")
        lines.append("")

    lines += ["## 用户权力", ""]
    authority = config.user_authority
    lines += [
        f"- 最终批准：{'是' if authority.final_approval else '否'}",
        f"- 可否决：{'是' if authority.can_veto else '否'}",
        f"- 可退回：{'是' if authority.can_return else '否'}",
        f"- 可召集紧急会议：{'是' if authority.can_convene_emergency else '否'}",
        f"- 可覆盖否决：{'是' if authority.can_override_veto else '否'}",
        f"- 默认约束力：{'绑定' if authority.binding_default else '建议'}",
    ]
    if authority.notes:
        lines.append(f"- 说明：{authority.notes}")
    lines.append("")

    if config.provenance.notes:
        lines += ["## 组装说明", "", config.provenance.notes, ""]
    return normalize_cn_text("\n".join(lines).strip() + "\n")


def render_diff_md(diff: ParliamentDiff) -> str:
    lines = [f"# Parliament Diff", "", f"> {diff.summary}", ""]
    if not diff.changes:
        lines.append("无变化。")
        return normalize_cn_text("\n".join(lines) + "\n")
    lines += ["| 路径 | 变化 | 之前 | 之后 |", "|---|---|---|---|"]
    for change in diff.changes:
        before = "" if change.before is None else str(change.before)
        after = "" if change.after is None else str(change.after)
        if len(before) > 80:
            before = before[:77] + "..."
        if len(after) > 80:
            after = after[:77] + "..."
        lines.append(f"| `{change.path}` | {change.kind} | {before} | {after} |")
    return normalize_cn_text("\n".join(lines) + "\n")
