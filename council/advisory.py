"""模式一：轻量参谋圆桌。

流程：
1. 每位参谋独立给出判断、关键 claim、风险、未知、假设；
2. 独立 fact_checker 核查所有 claim；
3. 核查报告回灌给每位参谋，允许修正；
4. 中立主席综合建议、分歧、假设、未知与风险。
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

from .advisory_schema import (
    AdvisorOpinion,
    AdvisoryRequest,
    AdvisoryResult,
    FactCheckItem,
    FactCheckReport,
    KeyClaim,
    RevisedOpinion,
)
from .persona_registry import PersonaRegistry
from .persona_schema import PersonaCard

_JSON_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


class AdvisoryError(ValueError):
    """参谋圆桌调用或解析失败。"""


def _extract_json(text: str) -> dict:
    candidates = []
    match = _JSON_FENCE.search(text)
    if match:
        candidates.append(match.group(1).strip())
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        candidates.append(text[start : end + 1])
    candidates.append(text.strip())
    for candidate in candidates:
        try:
            value = json.loads(candidate)
            if isinstance(value, dict):
                return value
        except json.JSONDecodeError:
            continue
    raise AdvisoryError(f"无法解析 JSON: {text[:300]}")


def _as_str(value: Any, default: str = "") -> str:
    return str(value).strip() if value is not None else default


def _confidence(value: Any, default: str = "medium") -> str:
    text = _as_str(value, default).lower()
    return text if text in {"low", "medium", "high"} else default


def _basis(value: Any) -> str:
    text = _as_str(value, "assumption").lower()
    return text if text in {"context", "general", "assumption"} else "assumption"


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [part.strip() for part in value.splitlines() if part.strip()]
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return [str(value)]


def persona_summary(persona: PersonaCard) -> str:
    identity = persona.identity
    worldview = persona.worldview
    heuristics = persona.decision_heuristics
    lines = [
        f"姓名：{persona.name}",
        f"身份：{identity.context or identity.bio}",
        f"核心价值：{'、'.join(worldview.core_values) or '未注明'}",
    ]
    if heuristics.questions:
        lines.append("决策启发式：" + "；".join(heuristics.questions[:5]))
    if persona.red_lines:
        lines.append("红线：" + "；".join(persona.red_lines[:5]))
    if heuristics.risk_attitude:
        lines.append(f"风险态度：{heuristics.risk_attitude}")
    return "\n".join(lines)


def _claims_from(data: dict) -> list[KeyClaim]:
    claims: list[KeyClaim] = []
    for item in data.get("key_claims") or []:
        if isinstance(item, str):
            claims.append(KeyClaim(claim=item))
            continue
        if not isinstance(item, dict):
            continue
        text = _as_str(item.get("claim") or item.get("text"))
        if not text:
            continue
        claims.append(
            KeyClaim(
                claim=text,
                basis=_basis(item.get("basis")),  # type: ignore[arg-type]
                confidence=_confidence(item.get("confidence")),  # type: ignore[arg-type]
            )
        )
    return claims


def _opinion_from(data: dict, persona: PersonaCard) -> AdvisorOpinion:
    return AdvisorOpinion(
        advisor_id=persona.id,
        name=persona.name,
        position=_as_str(data.get("position")),
        recommendation=_as_str(data.get("recommendation")),
        key_claims=_claims_from(data),
        risks=_as_list(data.get("risks")),
        unknowns=_as_list(data.get("unknowns")),
        assumptions=_as_list(data.get("assumptions")),
        confidence=_confidence(data.get("confidence")),  # type: ignore[arg-type]
    )


def _fact_check_from(data: dict) -> FactCheckReport:
    items: list[FactCheckItem] = []
    for item in data.get("items") or data.get("verdicts") or []:
        if not isinstance(item, dict):
            continue
        claim = _as_str(item.get("claim") or item.get("text"))
        if not claim:
            continue
        status = _as_str(item.get("status"), "unknown") or "unknown"
        if status not in {"supported", "unsupported", "contested", "unknown"}:
            status = "unknown"
        items.append(
            FactCheckItem(
                claim=claim,
                status=status,  # type: ignore[arg-type]
                note=_as_str(item.get("note") or item.get("reason")),
                correction=_as_str(item.get("correction")),
                evidence_ids=_as_list(item.get("evidence_ids") or item.get("evidence") or item.get("sources")),
            )
        )
    return FactCheckReport(
        items=items,
        evidence_gaps=_as_list(data.get("evidence_gaps")),
        summary=_as_str(data.get("summary")),
        reliability=_confidence(data.get("reliability"), "low"),  # type: ignore[arg-type]
    )


def _revised_from(data: dict, persona: PersonaCard) -> RevisedOpinion:
    return RevisedOpinion(
        advisor_id=persona.id,
        name=persona.name,
        changed=bool(data.get("changed")),
        reason=_as_str(data.get("reason")),
        final_recommendation=_as_str(data.get("final_recommendation") or data.get("recommendation")),
        remaining_disagreements=_as_list(data.get("remaining_disagreements")),
        confidence=_confidence(data.get("confidence")),  # type: ignore[arg-type]
    )


class AdvisoryCouncil:
    def __init__(
        self,
        backend,
        personas: PersonaRegistry | None = None,
        max_context_chars: int = 12_000,
    ) -> None:
        self.backend = backend
        self.personas = personas or PersonaRegistry()
        self.max_context_chars = max_context_chars

    def run(self, request: AdvisoryRequest) -> AdvisoryResult:
        started = time.time()
        persona_cards = [self.personas.get(pid) for pid in request.personas]
        if not persona_cards:
            raise AdvisoryError("至少需要一位参谋")
        evidence = [
            item.model_copy(update={"id": item.id or f"E{index + 1}"})
            for index, item in enumerate(request.evidence)
        ]
        if evidence:
            request = request.model_copy(update={"evidence": evidence})
        context = request.context[: self.max_context_chars]
        trace: list[dict] = []

        initial: list[AdvisorOpinion] = []
        for persona in persona_cards:
            prompt = self._initial_prompt(request, context, persona)
            raw = self.backend.complete(prompt)
            trace.append({"stage": "initial", "actor": persona.id, "raw": raw})
            data = _extract_json(raw)
            initial.append(_opinion_from(data, persona))

        fact_check = self._fact_check(request, context, initial, trace)
        revised: list[RevisedOpinion] = []
        for persona, opinion in zip(persona_cards, initial):
            prompt = self._revision_prompt(request, context, persona, opinion, fact_check)
            raw = self.backend.complete(prompt)
            trace.append({"stage": "revision", "actor": persona.id, "raw": raw})
            revised.append(_revised_from(_extract_json(raw), persona))

        chair_raw = self.backend.complete(self._chair_prompt(request, context, initial, fact_check, revised))
        trace.append({"stage": "chair", "actor": "chair", "raw": chair_raw})
        chair = _extract_json(chair_raw)

        result = AdvisoryResult(
            question=request.question,
            recommendation=_as_str(chair.get("recommendation")),
            confidence=_as_str(chair.get("confidence"), "medium") or "medium",  # type: ignore[arg-type]
            consensus=_as_str(chair.get("consensus")),
            dissents=_as_list(chair.get("dissents")),
            assumptions=_as_list(chair.get("assumptions")),
            unknowns=_as_list(chair.get("unknowns")),
            risks=_as_list(chair.get("risks")),
            evidence_gaps=_as_list(chair.get("evidence_gaps")) or fact_check.evidence_gaps,
            next_actions=_as_list(chair.get("next_actions")),
            initial_opinions=initial,
            fact_check=fact_check,
            revised_opinions=revised,
            evidence=evidence,
            trace=trace,
        )
        if not result.recommendation:
            raise AdvisoryError("主席未给出 recommendation")
        result.trace.append({"stage": "meta", "elapsed_seconds": round(time.time() - started, 2)})
        return result

    # -- prompts ------------------------------------------------------

    def _base_context(self, request: AdvisoryRequest, context: str) -> str:
        options = "\n".join(f"- {option}" for option in request.options) or "- （未提供）"
        constraints = "\n".join(f"- {item}" for item in request.constraints) or "- （未提供）"
        if request.evidence:
            lines = []
            for index, item in enumerate(request.evidence):
                evidence_id = item.id or f"E{index + 1}"
                label = item.title or "证据"
                url = f" ({item.url})" if item.url else ""
                snapshot = item.snippet or item.source or "（无摘要）"
                lines.append(f"[{evidence_id}] {label}{url}: {snapshot}")
            evidence_text = "\n".join(lines)
        else:
            evidence_text = "（无外部证据）"
        return (
            f"【问题】\n{request.question}\n\n"
            f"【背景与材料】\n{context or '（无）'}\n\n"
            f"【外部证据包】\n{evidence_text}\n\n"
            f"【可选方案】\n{options}\n\n"
            f"【约束】\n{constraints}\n\n"
            f"【风险级别】{request.stakes}\n"
            f"【期望输出】{request.desired_output}"
        )

    def _initial_prompt(self, request: AdvisoryRequest, context: str, persona: PersonaCard) -> str:
        return (
            f"你是参谋圆桌中的成员：\n{persona_summary(persona)}\n\n"
            f"{self._base_context(request, context)}\n\n"
            "【任务】独立给出你的判断。不要迎合他人，不要假装拥有未提供的事实。"
            "区分：哪些来自材料（context）、哪些是一般知识（general）、哪些是假设（assumption）。"
            "如果有【外部证据包】，优先依据它，并注意证据的适用范围与时效。"
            "只输出 JSON：\n"
            '{"position":"你的总体判断",'
            '"recommendation":"你建议选哪个方案/怎么做",'
            '"key_claims":[{"claim":"关键事实或判断","basis":"context|general|assumption","confidence":"low|medium|high"}],'
            '"risks":["..."],"unknowns":["..."],"assumptions":["..."],"confidence":"low|medium|high"}'
        )

    def _fact_check(
        self,
        request: AdvisoryRequest,
        context: str,
        opinions: list[AdvisorOpinion],
        trace: list[dict],
    ) -> FactCheckReport:
        claims = []
        for opinion in opinions:
            for claim in opinion.key_claims:
                claims.append(f"- [{opinion.name}] {claim.claim}（自述依据：{claim.basis}）")
        claim_text = "\n".join(claims) or "- （参谋未给出关键 claim）"
        prompt = (
            "你是独立事实核查员，不是议员，也不参与最终建议。\n"
            "你的职责是核查其他参谋的关键 claim，防止议会把未经证实的内容当成事实。\n"
            "优先依据【背景与材料】和【外部证据包】；不能确认就标 unknown，不要编造来源。\n"
            "映射规则：证据/材料直接支持 -> supported；与证据冲突 -> unsupported；证据互相矛盾或只支持一部分 -> contested；"
            "没有证据且无法确认 -> unknown。\n"
            "每条 claim 若使用了外部证据，必须在 evidence_ids 中写出 [E#] 编号；没有证据支持时 evidence_ids 留空。\n\n"
            f"{self._base_context(request, context)}\n\n"
            f"【待核查 claim】\n{claim_text}\n\n"
            "对每条 claim 给出 supported / unsupported / contested / unknown，并指出证据缺口。"
            "如果 claim 含数字、因果、时间或外部事实，而材料没有支持，应标 unknown 或 contested。\n"
            "只输出 JSON：\n"
            '{"items":[{"claim":"...","status":"supported|unsupported|contested|unknown",'
            '"note":"理由","correction":"如有错误，给出修正","evidence_ids":["E1"]}],'
            '"evidence_gaps":["..."],"summary":"总体核查结论","reliability":"low|medium|high"}'
        )
        raw = self.backend.complete(prompt)
        trace.append({"stage": "fact_check", "actor": "fact_checker", "raw": raw})
        return _fact_check_from(_extract_json(raw))

    def _revision_prompt(
        self,
        request: AdvisoryRequest,
        context: str,
        persona: PersonaCard,
        opinion: AdvisorOpinion,
        fact_check: FactCheckReport,
    ) -> str:
        return (
            f"你是参谋圆桌成员：\n{persona_summary(persona)}\n\n"
            f"{self._base_context(request, context)}\n\n"
            "【你的初稿】\n"
            f"{json.dumps(opinion.model_dump(), ensure_ascii=False, indent=2)}\n\n"
            "【独立事实核查员的报告】\n"
            f"{json.dumps(fact_check.model_dump(), ensure_ascii=False, indent=2)}\n\n"
            "【任务】根据核查报告修正你的判断。不要因为其他参谋的压力而改变；"
            "只有核查报告指出错误、证据缺口或你原先把假设当事实时，才应修正。"
            "只输出 JSON：\n"
            '{"changed":true/false,"reason":"为什么改/不改",'
            '"final_recommendation":"最终建议","remaining_disagreements":["..."],'
            '"confidence":"low|medium|high"}'
        )

    def _chair_prompt(
        self,
        request: AdvisoryRequest,
        context: str,
        initial: list[AdvisorOpinion],
        fact_check: FactCheckReport,
        revised: list[RevisedOpinion],
    ) -> str:
        return (
            "你是中立的参谋圆桌主席，不属于任何一位参谋。\n"
            "你的任务是综合意见，而不是制造虚假共识。必须保留最强反对意见、未知和证据缺口。\n\n"
            f"{self._base_context(request, context)}\n\n"
            "【参谋初稿】\n"
            f"{json.dumps([item.model_dump() for item in initial], ensure_ascii=False, indent=2)}\n\n"
            "【事实核查】\n"
            f"{json.dumps(fact_check.model_dump(), ensure_ascii=False, indent=2)}\n\n"
            "【参谋修正】\n"
            f"{json.dumps([item.model_dump() for item in revised], ensure_ascii=False, indent=2)}\n\n"
            "只输出 JSON：\n"
            '{"recommendation":"最终建议，明确、可执行",'
            '"confidence":"low|medium|high",'
            '"consensus":"共识程度与理由",'
            '"dissents":["最强反对意见"],'
            '"assumptions":["建议依赖的假设"],'
            '"unknowns":["仍未知的关键信息"],'
            '"risks":["主要风险"],'
            '"evidence_gaps":["证据缺口"],'
            '"next_actions":["建议的下一步验证/行动"]}'
        )


__all__ = ["AdvisoryCouncil", "AdvisoryError", "persona_summary"]
