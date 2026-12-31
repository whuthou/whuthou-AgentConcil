"""模式一附加评估：盲评。

对 5 个已有场景，把 baseline 与 advisory 的建议匿名化为 A/B，分别以两种顺序让评审模型盲评，
减少“来源标签”和“位置顺序”偏差。注意：评审模型仍是同一 DeepSeek 模型，只是看不到来源标签。

运行：
    python scripts/run_advisory_blind_eval.py
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from council.meeting_runner import DeepSeekBackend  # noqa: E402

CRITERIA = [
    "decision_clarity",
    "risk_uncertainty",
    "evidence_discipline",
    "actionability",
    "dissent_transparency",
    "overall_usefulness",
]

JUDGE_PROMPT = """你是独立评审员，比较针对同一决策问题的两份建议 A 和 B。

请只依据建议内容评分，不要猜测哪份来自单 Agent 或参谋团。
长度不是质量；请忽略“更长的版本看起来更完整”的偏差。
如果某份建议被更长篇幅包装，但核心判断和证据纪律更差，应如实评分。

【问题】
{question}

【背景】
{context}

【建议 A】
{A}

【建议 B】
{B}

按 1-5 分评价（5 最好）：
- decision_clarity：建议是否明确
- risk_uncertainty：是否暴露风险、未知和不确定性
- evidence_discipline：是否区分事实/假设/证据缺口
- actionability：下一步是否可执行
- dissent_transparency：是否保留反对意见或替代方案
- overall_usefulness：作为决策辅助的整体价值

只输出 JSON：
{{"scores":{{"A":{{"decision_clarity":1,"risk_uncertainty":1,"evidence_discipline":1,"actionability":1,"dissent_transparency":1,"overall_usefulness":1}},
"B":{{"decision_clarity":1,"risk_uncertainty":1,"evidence_discipline":1,"actionability":1,"dissent_transparency":1,"overall_usefulness":1}}}},
"winner":"A|B|tie","reason":"一句话理由"}}
"""


def _parse(text: str) -> dict:
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError(f"无法解析: {text[:200]}")
    return json.loads(text[start : end + 1])


def _judge(backend, case: dict, first: str, second: str, mapping: dict) -> dict:
    prompt = JUDGE_PROMPT.format(
        question=case["question"],
        context=case["context"],
        A=first,
        B=second,
    )
    raw = backend.complete(prompt)
    data = _parse(raw)
    winner = data.get("winner", "tie")
    if winner in {"A", "B"}:
        winner = mapping[winner]
    else:
        winner = "tie"
    return {"raw": data, "winner_selected": winner}


def main() -> int:
    backend = DeepSeekBackend(max_tokens=1800)
    cases = []
    for path in sorted((ROOT / "runs" / "advisory_eval").glob("case_*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        cases.append((path.stem, data))

    results = []
    for index, (case_id, data) in enumerate(cases):
        baseline = data["baseline"].get("recommendation", "")
        advisory = data["advisory"].get("recommendation", "")
        rng = random.Random(2026 + index)
        order = ["baseline", "advisory"]
        rng.shuffle(order)
        mapping = {("A" if i == 0 else "B"): name for i, name in enumerate(order)}
        first = baseline if order[0] == "baseline" else advisory
        second = baseline if order[1] == "baseline" else advisory
        print(f"[{index + 1}/{len(cases)}] {case_id}: order={order}", flush=True)
        first_judge = _judge(backend, data["case"], first, second, mapping)

        reverse_map = {"A": mapping["B"], "B": mapping["A"]}
        second_judge = _judge(backend, data["case"], second, first, reverse_map)
        if first_judge["winner_selected"] == second_judge["winner_selected"]:
            winner = first_judge["winner_selected"]
        else:
            winner = "tie/position-inconsistent"
        results.append(
            {
                "case_id": case_id,
                "title": data["case"]["title"],
                "order_first": order,
                "judge_first": first_judge,
                "judge_second_order": list(reversed(order)),
                "judge_second": second_judge,
                "final_winner": winner,
            }
        )

    baseline_wins = sum(1 for item in results if item["final_winner"] == "baseline")
    advisory_wins = sum(1 for item in results if item["final_winner"] == "advisory")
    ties = len(results) - baseline_wins - advisory_wins

    # average scores by source, across both orders
    totals = {
        "baseline": {key: 0.0 for key in CRITERIA},
        "advisory": {key: 0.0 for key in CRITERIA},
    }
    counts = {"baseline": 0, "advisory": 0}
    for item, (_, data) in zip(results, cases):
        order = item["order_first"]
        mapping = {"A": order[0], "B": order[1]}
        for judge in (item["judge_first"], item["judge_second"]):
            for label in ("A", "B"):
                source = mapping[label] if judge is item["judge_first"] else (order[1] if label == "A" else order[0])
                scores = judge["raw"].get("scores", {}).get(label, {})
                for key in CRITERIA:
                    if key in scores:
                        totals[source][key] += float(scores[key])
                counts[source] += 1

    avg = {
        source: {key: round(totals[source][key] / max(counts[source], 1), 2) for key in CRITERIA}
        for source in totals
    }
    output = {
        "model": "deepseek-chat",
        "protocol": "two orderings per case; A/B labels blind; same model as generator",
        "cases": results,
        "summary": {
            "baseline_wins": baseline_wins,
            "advisory_wins": advisory_wins,
            "ties_or_position_inconsistent": ties,
            "average_scores": avg,
            "judge_runs": counts,
        },
    }
    out_path = ROOT / "runs" / "advisory_eval" / "blind_judge.json"
    out_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# 模式一盲评：单 Agent vs 参谋圆桌",
        "",
        "> 评审模型：DeepSeek（与生成模型相同，但看不到 A/B 来源标签）。",
        "> 每个场景两种顺序各评一次；若两种顺序结论不一致，记为 position-inconsistent。",
        "> 长度不作为评分标准，并明确提示评审避免“长文更完整”的偏差。",
        "",
        "## 汇总",
        "",
        f"- baseline 胜：{baseline_wins}",
        f"- advisory 胜：{advisory_wins}",
        f"- 平局/顺序不一致：{ties}",
        "",
        "## 平均分",
        "",
        "| 指标 | baseline | advisory |",
        "|---|---:|---:|",
    ]
    for key in CRITERIA:
        lines.append(f"| {key} | {avg['baseline'][key]} | {avg['advisory'][key]} |")
    lines += ["", "## 各场景", "", "| 场景 | 最终胜者 | 评审理由（第一次） |", "|---|---|---|"]
    for item in results:
        reason = str(item["judge_first"]["raw"].get("reason", "")).replace("|", "/")
        lines.append(f"| {item['title']} | {item['final_winner']} | {reason} |")
    lines += ["", "原始结果：`runs/advisory_eval/blind_judge.json`", ""]
    report_path = ROOT / "docs" / "advisory-blind-eval.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    print("written", out_path)
    print("written", report_path)
    print("summary", output["summary"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
