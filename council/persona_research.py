"""人物研究：生成研究模板、校验研究档案、合并为人物内核。"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from .persona_schema import (
    PersonaCard,
    PersonaDossier,
    PersonaQuote,
    PersonaRequest,
    PersonaResearchSpec,
    PersonaSource,
)
from .schema import ValidationReport
from .text import normalize_cn_text

DEFAULT_DISCLAIMER = (
    "这是基于公开资料与公开言论的风格化思想模拟，不代表本人真实发言，"
    "也不构成对历史人物的完整评价。"
)

DEFAULT_FIDELITY_RULES = [
    "区分 documented（有据可查）、inferred（合理推断）、contested（存在争议）、unknown（未知）。",
    "所有直接引文必须绑定 source_id，并保留上下文；禁止编造引文。",
    "没有来源的判断必须标为 inferred，并说明推断依据。",
    "至少包含一个批评性/争议性视角，避免把人物写成单一面向的偶像。",
    "明确写出人物的 era_horizon：他不可能知道哪些后来发生的事。",
]


def load_persona_request(path: Path | str) -> PersonaRequest:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if raw is None:
        raise ValueError(f"人物请求为空: {path}")
    return PersonaRequest.model_validate(raw)


def default_research_questions(request: PersonaRequest) -> list[str]:
    questions = list(request.focus_questions)
    questions.extend(
        [
            "这个人如何理解权力、秩序与变革？",
            "他在关键议题上依据什么做判断（原则、利益、历史经验、宗教、科学）？",
            "他的论证与修辞有什么可辨识的特征？",
            "他的思想中有哪些内在矛盾、 blind spots 与时代局限？",
            "哪些后来发生的事是他不可能知道的？",
        ]
    )
    # 去重且保序
    seen: set[str] = set()
    result: list[str] = []
    for question in questions:
        if question not in seen:
            seen.add(question)
            result.append(question)
    return result


def build_research_spec(request: PersonaRequest) -> PersonaResearchSpec:
    light = request.priority == "light"
    required_sources = (
        [
            "至少 2 个一手来源（演说、著作、书信、日记、官方文件）",
            "至少 1 个二手传记或学术研究",
            "至少 1 个批评性/争议性视角（可以并入二手研究）",
        ]
        if light
        else [
            "至少 3 个一手来源（演说、著作、书信、日记、官方文件）",
            "至少 2 个二手传记或学术研究",
            "至少 1 个明确的批评性/争议性视角",
        ]
    )
    return PersonaResearchSpec(
        spec_id=f"{request.persona_id}-research-v1",
        persona_id=request.persona_id,
        name=request.name,
        period=normalize_cn_text(request.period),
        scope=normalize_cn_text(
            request.scope
            or "政治思想、决策方式、修辞风格、时代局限与争议"
        ),
        research_questions=[normalize_cn_text(q) for q in default_research_questions(request)],
        required_sources=required_sources,
        fidelity_rules=list(DEFAULT_FIDELITY_RULES),
        disclaimers=[DEFAULT_DISCLAIMER],
        priority=request.priority,
        notes=normalize_cn_text(request.notes),
    )


def _source_counts(sources: list[PersonaSource]) -> dict[str, int]:
    counts = {"primary": 0, "secondary": 0, "critical": 0, "reference": 0, "other": 0}
    for source in sources:
        counts[source.kind] = counts.get(source.kind, 0) + 1
    return counts


def validate_dossier(
    spec: PersonaResearchSpec,
    dossier: PersonaDossier,
) -> ValidationReport:
    report = ValidationReport()
    if dossier.persona_id != spec.persona_id:
        report.add("error", "persona-mismatch", f"dossier persona_id={dossier.persona_id} 与 spec {spec.persona_id} 不一致")
    if dossier.spec_id != spec.spec_id:
        report.add("warning", "spec-mismatch", f"dossier spec_id={dossier.spec_id} 与 spec {spec.spec_id} 不一致")

    if not dossier.identity.full_name.strip():
        report.add("error", "missing-name", "dossier 缺少人物姓名")
    if not dossier.source_canon:
        report.add("error", "no-sources", "dossier 没有任何来源")
        return report

    source_ids: set[str] = set()
    for source in dossier.source_canon:
        if source.id in source_ids:
            report.add("error", "duplicate-source", f"重复的来源 id: {source.id}")
        source_ids.add(source.id)

    for belief in dossier.worldview.beliefs:
        for source_id in belief.source_ids:
            if source_id not in source_ids:
                report.add("error", "unknown-source", f"信念「{belief.topic}」引用了不存在的来源 {source_id}")
        if belief.fidelity == "documented" and not belief.source_ids:
            report.add("warning", "unsourced-documented", f"信念「{belief.topic}」标为 documented 但没有来源")

    for tension in dossier.tensions:
        for source_id in tension.source_ids:
            if source_id not in source_ids:
                report.add("error", "unknown-source", f"张力「{tension.title}」引用了不存在的来源 {source_id}")

    for quote in dossier.quotes:
        if quote.source_id not in source_ids:
            report.add("error", "unknown-source", f"引文引用了不存在的来源 {quote.source_id}")

    counts = _source_counts(dossier.source_canon)
    if spec.priority == "deep":
        if counts["primary"] < 3:
            report.add("warning", "few-primary", f"一手来源只有 {counts['primary']} 个，深研建议至少 3 个")
        if counts["secondary"] + counts["critical"] < 2:
            report.add("warning", "few-secondary", "二手/批评研究少于 2 个")
        if counts["critical"] < 1:
            report.add("warning", "no-critical", "缺少批评性/争议性视角")
    else:
        if counts["primary"] < 2:
            report.add("warning", "few-primary", f"一手来源只有 {counts['primary']} 个，轻研建议至少 2 个")
        if counts["secondary"] + counts["critical"] < 1:
            report.add("warning", "few-secondary", "缺少二手/批评研究")

    if len(dossier.worldview.core_values) < 2:
        report.add("warning", "few-values", "核心价值少于 2 条")
    if len(dossier.worldview.beliefs) < 2:
        report.add("warning", "few-beliefs", "世界观信念少于 2 条")
    if not dossier.decision_heuristics.questions:
        report.add("warning", "no-questions", "没有决策启发式问题")
    if not dossier.era_horizon and not dossier.fidelity.era_horizon:
        report.add("warning", "no-era-horizon", "没有时代视界说明")
    if dossier.status == "needs_user":
        report.add("warning", "needs-user", "研究档案标记为 needs_user，合并前应询问用户")
    if dossier.open_questions:
        report.add("warning", "open-questions", f"仍有 {len(dossier.open_questions)} 个待决问题")
    if not spec.disclaimers:
        report.add("error", "no-disclaimer", "研究模板没有免责声明")
    return report


def validate_persona_card(card: PersonaCard) -> ValidationReport:
    report = ValidationReport()
    if not card.source_canon:
        report.add("error", "no-sources", "人物卡没有来源")
        return report

    source_ids: set[str] = set()
    for source in card.source_canon:
        if source.id in source_ids:
            report.add("error", "duplicate-source", f"重复的来源 id: {source.id}", card.id)
        source_ids.add(source.id)

    for belief in card.worldview.beliefs:
        for source_id in belief.source_ids:
            if source_id not in source_ids:
                report.add("error", "unknown-source", f"信念「{belief.topic}」引用了不存在的来源 {source_id}", card.id)
        if belief.fidelity == "documented" and not belief.source_ids:
            report.add("warning", "unsourced-documented", f"信念「{belief.topic}」标为 documented 但没有来源", card.id)

    for tension in card.tensions:
        for source_id in tension.source_ids:
            if source_id not in source_ids:
                report.add("error", "unknown-source", f"张力「{tension.title}」引用了不存在的来源 {source_id}", card.id)

    for quote in card.quotes:
        if quote.source_id not in source_ids:
            report.add("error", "unknown-source", f"引文引用了不存在的来源 {quote.source_id}", card.id)
        if not quote.quote.strip():
            report.add("warning", "empty-quote", "存在空引文", card.id)

    if len(card.worldview.core_values) < 2:
        report.add("warning", "few-values", "核心价值少于 2 条", card.id)
    if not card.worldview.beliefs:
        report.add("warning", "no-beliefs", "没有世界观信念", card.id)
    if not card.decision_heuristics.questions:
        report.add("warning", "no-questions", "没有决策启发式问题", card.id)
    if not card.era_horizon and not card.fidelity.era_horizon:
        report.add("warning", "no-era-horizon", "没有时代视界说明", card.id)
    if not card.disclaimer:
        report.add("warning", "no-disclaimer", "没有模拟声明", card.id)
    if len(card.source_canon) < 3:
        report.add("warning", "few-sources", f"来源只有 {len(card.source_canon)} 个，建议至少 3 个", card.id)

    counts = _source_counts(card.source_canon)
    if counts["primary"] < 2:
        report.add("warning", "few-primary", f"一手来源只有 {counts['primary']} 个", card.id)
    if card.mode == "research" and not card.research_spec_id:
        report.add("warning", "no-spec-id", "research 模式人物缺少 research_spec_id", card.id)
    if card.open_questions and card.mode == "research":
        report.add("warning", "open-questions", f"仍有 {len(card.open_questions)} 个待决问题", card.id)
    return report


def merge_dossier(
    spec: PersonaResearchSpec,
    dossier: PersonaDossier,
) -> tuple[PersonaCard | None, ValidationReport]:
    report = validate_dossier(spec, dossier)
    if report.errors:
        return None, report

    card = PersonaCard(
        id=dossier.persona_id,
        name=dossier.identity.full_name or spec.name,
        mode="research",
        identity=dossier.identity,
        source_canon=dossier.source_canon,
        quotes=[PersonaQuote(**quote.model_dump()) for quote in dossier.quotes],
        worldview=dossier.worldview,
        decision_heuristics=dossier.decision_heuristics,
        rhetoric=dossier.rhetoric,
        tensions=dossier.tensions,
        blind_spots=dossier.blind_spots,
        red_lines=dossier.red_lines,
        era_horizon=dossier.era_horizon or dossier.fidelity.era_horizon,
        fidelity=dossier.fidelity,
        disclaimer=" ".join(spec.disclaimers).strip(),
        source_notes=dossier.curator_notes,
        version="0.1",
        research_spec_id=spec.spec_id,
        open_questions=dossier.open_questions,
        created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    card_report = validate_persona_card(card)
    report.issues.extend(card_report.issues)
    return card, report


def persona_to_dict(card: PersonaCard) -> dict[str, Any]:
    return card.model_dump(mode="python")


def save_persona_card(path: Path | str, card: PersonaCard) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        yaml.safe_dump([persona_to_dict(card)], allow_unicode=True, sort_keys=False, width=120),
        encoding="utf-8",
    )
    return target
