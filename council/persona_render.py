"""人物卡与会话包渲染。"""

from __future__ import annotations

import json
import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .persona_schema import (
    ROLE_LABELS,
    CompiledPrompt,
    PersonaCard,
    PositionBrief,
    SessionBrief,
)
from .schema import ValidationReport
from .text import normalize_cn_text

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"

_env = Environment(
    loader=FileSystemLoader(str(TEMPLATE_DIR)),
    autoescape=select_autoescape(enabled_extensions=()),
    trim_blocks=True,
    lstrip_blocks=True,
)


def _safe_filename(value: str) -> str:
    cleaned = re.sub(r"[^0-9A-Za-z_\-\u4e00-\u9fff]+", "_", value).strip("_")
    return cleaned or "item"


def _collapse_blank_lines(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", text)


def _fix_markdown_spacing(text: str) -> str:
    # blockquote 后补一个空行，避免模拟声明/正文被当作引用的一部分
    text = re.sub(r"(?m)^(> .*)\n(?!\n)", r"\1\n\n", text)
    return text


def render_persona_md(card: PersonaCard) -> str:
    template = _env.get_template("persona_card.md.j2")
    rendered = template.render(card=card)
    return _collapse_blank_lines(_fix_markdown_spacing(normalize_cn_text(rendered)))


def render_session_roster(brief: SessionBrief, prompts: list[CompiledPrompt]) -> str:
    template = _env.get_template("session_roster.md.j2")
    rendered = template.render(brief=brief, prompts=prompts, role_labels=ROLE_LABELS)
    return _collapse_blank_lines(normalize_cn_text(rendered))


def write_persona_bundle(cards: list[PersonaCard], out_dir: Path | str) -> dict[str, object]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths: list[str] = []
    for card in cards:
        path = out / (_safe_filename(card.id) + ".md")
        path.write_text(render_persona_md(card), encoding="utf-8")
        paths.append(str(path))
    (out / "personas.json").write_text(
        json.dumps([card.model_dump() for card in cards], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return {"out_dir": str(out), "card_files": paths, "personas_json": str(out / "personas.json")}


def write_session_bundle(
    brief: SessionBrief,
    prompts: list[CompiledPrompt],
    report: ValidationReport,
    out_dir: Path | str,
) -> dict[str, object]:
    out = Path(out_dir)
    prompt_dir = out / "prompts"
    prompt_dir.mkdir(parents=True, exist_ok=True)

    (out / "session.json").write_text(
        json.dumps(brief.model_dump(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out / "roster.md").write_text(render_session_roster(brief, prompts), encoding="utf-8")
    (out / "position_brief.schema.json").write_text(
        json.dumps(PositionBrief.model_json_schema(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out / "validation.md").write_text(
        "# 校验报告\n\n```text\n" + report.render() + "\n```\n", encoding="utf-8"
    )

    prompt_paths: list[str] = []
    for prompt in prompts:
        path = prompt_dir / (_safe_filename(prompt.persona_id or prompt.procedural_role or prompt.name) + ".txt")
        path.write_text(prompt.system_prompt, encoding="utf-8")
        prompt_paths.append(str(path))

    return {
        "out_dir": str(out),
        "session": str(out / "session.json"),
        "roster": str(out / "roster.md"),
        "validation": str(out / "validation.md"),
        "position_schema": str(out / "position_brief.schema.json"),
        "prompt_files": prompt_paths,
    }
