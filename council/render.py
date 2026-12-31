"""渲染角色卡为 Markdown / JSON / 纯文本提示词。"""

from __future__ import annotations

import json
import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .schema import (
    ISSUE_LABELS,
    ISSUE_NAMES,
    ROLE_LABELS,
    RoleCard,
    Session,
    ValidationReport,
    ideology_labels,
    stance_label,
)

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"

_env = Environment(
    loader=FileSystemLoader(str(TEMPLATE_DIR)),
    autoescape=select_autoescape(enabled_extensions=()),
    trim_blocks=True,
    lstrip_blocks=True,
)


def _safe_filename(value: str) -> str:
    cleaned = re.sub(r"[^0-9A-Za-z_\-\u4e00-\u9fff]+", "_", value).strip("_")
    return cleaned or "card"


def _stance_rows(card: RoleCard) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for issue, value in card.stances().items():
        if value == 0:
            continue
        low, high = ISSUE_LABELS[issue]
        rows.append(
            {
                "issue": issue,
                "label": f"{low} ↔ {high}",
                "value": value,
                "position": stance_label(issue, value),
            }
        )
    return rows


def _ideology_rows(card: RoleCard) -> list[dict[str, object]]:
    labels = ideology_labels(card.ideology)
    rows = [
        ("经济", "economic", "国家干预/再分配 ↔ 自由市场"),
        ("社会", "social", "进步/多元 ↔ 传统/秩序"),
        ("外交", "foreign", "鸽派/多边 ↔ 鹰派/单边"),
        ("制度", "institutional", "分权/改革 ↔ 集权/秩序"),
    ]
    return [
        {
            "name": name,
            "value": getattr(card.ideology, key),
            "label": labels[key],
            "axis": axis,
        }
        for name, key, axis in rows
    ]


def _collapse_blank_lines(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", text)


def render_card_md(card: RoleCard) -> str:
    template = _env.get_template("role_card.md.j2")
    rendered = template.render(
        card=card,
        stance_rows=_stance_rows(card),
        ideology_rows=_ideology_rows(card),
        role_labels=ROLE_LABELS,
        issue_labels=ISSUE_LABELS,
        issue_names=ISSUE_NAMES,
    )
    return _collapse_blank_lines(rendered)


def render_roster_md(session: Session, cards: list[RoleCard]) -> str:
    template = _env.get_template("roster.md.j2")
    voting_count = sum(1 for card in cards if card.voting)
    rendered = template.render(
        session=session,
        cards=cards,
        voting_count=voting_count,
        issue_labels=ISSUE_LABELS,
        issue_names=ISSUE_NAMES,
    )
    return _collapse_blank_lines(rendered)


def write_bundle(
    session: Session,
    cards: list[RoleCard],
    report: ValidationReport,
    out_dir: Path | str,
) -> dict[str, object]:
    """把一次构建的完整结果写到目录，返回关键路径。"""
    out = Path(out_dir)
    cards_dir = out / "role_cards"
    prompts_dir = out / "system_prompts"
    cards_dir.mkdir(parents=True, exist_ok=True)
    prompts_dir.mkdir(parents=True, exist_ok=True)

    (out / "cards.json").write_text(
        json.dumps([card.model_dump() for card in cards], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out / "session.json").write_text(
        json.dumps(session.model_dump(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out / "roster.md").write_text(render_roster_md(session, cards), encoding="utf-8")
    (out / "validation.md").write_text(
        "# 校验报告\n\n```text\n" + report.render() + "\n```\n", encoding="utf-8"
    )

    card_paths: list[str] = []
    prompt_paths: list[str] = []
    for card in cards:
        filename = _safe_filename(card.id) + ".md"
        path = cards_dir / filename
        path.write_text(render_card_md(card), encoding="utf-8")
        card_paths.append(str(path))

        prompt_path = prompts_dir / (_safe_filename(card.id) + ".txt")
        prompt_path.write_text(card.system_prompt, encoding="utf-8")
        prompt_paths.append(str(prompt_path))

    return {
        "out_dir": str(out),
        "roster": str(out / "roster.md"),
        "cards_json": str(out / "cards.json"),
        "validation": str(out / "validation.md"),
        "card_files": card_paths,
        "prompt_files": prompt_paths,
    }
