"""议席扩展建议：根据议题关键词推荐应补充的身份。

这一步只生成“候选席位 + 理由”，是否扩席由用户或议会后续表决决定。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel

from .registry import Registry
from .schema import RoleCard

DEFAULT_DOMAINS_PATH = Path(__file__).resolve().parent / "data" / "expansion" / "domains.yaml"


class ExpansionProposal(BaseModel):
    archetype: str
    name: str
    domain: str
    domain_label: str
    reason: str
    suggested_id: str
    score: int = 0
    priority: int = 0

    def to_member(self) -> dict[str, Any]:
        return {
            "id": self.suggested_id,
            "archetype": self.archetype,
            "name": self.name,
        }


def load_domains(path: Path | str | None = None) -> dict[str, Any]:
    target = Path(path) if path else DEFAULT_DOMAINS_PATH
    if not target.exists():
        raise FileNotFoundError(f"扩展规则文件不存在: {target}")
    data = yaml.safe_load(target.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict) or "domains" not in data:
        raise ValueError(f"扩展规则文件格式错误: {target}")
    return data


def _name_for(registry: Registry, archetype: str) -> str:
    try:
        raw = registry.get_raw(archetype)
    except Exception:
        return archetype
    return str(raw.get("name") or archetype)


def suggest_expansions(
    topic: str,
    cards: list[RoleCard],
    max_new: int = 3,
    registry: Registry | None = None,
    domains_path: Path | str | None = None,
) -> list[ExpansionProposal]:
    """根据议题文本推荐尚未在场的身份。

    评分：命中关键词数量；命中越多越靠前。没有命中时使用 generic 兜底。
    """
    if max_new <= 0:
        return []
    registry = registry or Registry()
    data = load_domains(domains_path)
    text = (topic or "").lower()
    present = {card.archetype for card in cards}

    ranked: list[tuple[int, dict[str, Any]]] = []
    for domain in data.get("domains", []):
        keywords = [str(keyword).lower() for keyword in domain.get("keywords", [])]
        hits = sum(1 for keyword in keywords if keyword and keyword in text)
        if hits:
            ranked.append((hits, domain))

    ranked.sort(key=lambda item: (-item[0], str(item[1].get("key", ""))))

    proposals: list[ExpansionProposal] = []
    seen: set[str] = set()
    priority = 0
    for hits, domain in ranked:
        for seat in domain.get("seats", []):
            archetype = str(seat.get("archetype", ""))
            if not archetype or archetype in present or archetype in seen:
                continue
            seen.add(archetype)
            proposals.append(
                ExpansionProposal(
                    archetype=archetype,
                    name=_name_for(registry, archetype),
                    domain=str(domain.get("key", "")),
                    domain_label=str(domain.get("label", "")),
                    reason=str(seat.get("reason", "")),
                    suggested_id=f"auto_{archetype}",
                    score=hits,
                    priority=priority,
                )
            )
            priority += 1
            if len(proposals) >= max_new:
                return proposals

    if proposals:
        return proposals

    # 兜底：议题没有命中关键词，也给几个通用监督视角。
    for seat in data.get("generic", []):
        archetype = str(seat.get("archetype", ""))
        if not archetype or archetype in present or archetype in seen:
            continue
        seen.add(archetype)
        proposals.append(
            ExpansionProposal(
                archetype=archetype,
                name=_name_for(registry, archetype),
                domain="generic",
                domain_label="通用监督",
                reason=str(seat.get("reason", "")),
                suggested_id=f"auto_{archetype}",
                score=0,
                priority=priority,
            )
        )
        priority += 1
        if len(proposals) >= max_new:
            break
    return proposals
