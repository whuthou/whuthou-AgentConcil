"""中文文本清理：折叠 YAML 折行产生的多余空格。"""

from __future__ import annotations

import re

_CJK = r"[\u4e00-\u9fff，。；：！？、“”‘’（）《》【】]"


def normalize_cn_text(text: str) -> str:
    """删除中文字符/标点之间的多余空格，保留缩进与显式段落换行。"""
    lines: list[str] = []
    for line in (text or "").splitlines():
        stripped = line.lstrip()
        leading = line[: len(line) - len(stripped)]
        stripped = re.sub(r"(?<=[，。；：！？、])\s+", "", stripped)
        stripped = re.sub(rf"(?<={_CJK})\s+(?={_CJK})", "", stripped)
        stripped = re.sub(r"[ \t]+", " ", stripped).rstrip()
        lines.append(leading + stripped)
    return "\n".join(lines).strip()
