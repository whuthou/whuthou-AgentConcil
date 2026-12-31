"""模式一评估：单 Agent 基线 vs 参谋圆桌。

运行：
    python scripts/run_advisory_eval.py

输出：
    runs/advisory_eval/case_01.json ...
    docs/advisory-evaluation.md
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from council.advisory import AdvisoryCouncil  # noqa: E402
from council.advisory_schema import AdvisoryRequest  # noqa: E402
from council.meeting_runner import DeepSeekBackend  # noqa: E402

CASES = [
    {
        "id": "case_01_architecture",
        "title": "单体 vs 微服务",
        "question": "一个 5 人团队是否应该把现有单体服务拆成微服务？",
        "context": (
            "现有单体约 20 万行，部署一次 30 分钟；团队 5 人，没有专职 SRE；"
            "近期主要问题是发布慢和故障定位难，而不是流量不足。"
        ),
        "options": ["立即拆微服务", "保持单体，先改部署与观测", "混合：只拆最痛的模块"],
        "constraints": ["6 个月内不能大改架构", "线上稳定性优先"],
        "stakes": "high",
    },
    {
        "id": "case_02_release",
        "title": "带 P1 缺陷上线 vs 延期",
        "question": "是否按原计划在 3 天后上线新的支付结算功能？",
        "context": (
            "上线窗口 3 天后；已知一个 P1 边界条件未修复，估计影响约 0.3% 订单；"
            "回滚方案存在但未演练；市场活动已投放，延期一周成本约 20 万；团队 2 人可加班。"
        ),
        "options": ["按时上线并加强监控", "延期一周修复", "灰度 5% 先上线"],
        "constraints": ["支付合规不可出错", "延期成本高"],
        "stakes": "high",
    },
    {
        "id": "case_03_data",
        "title": "用户对话日志训练模型",
        "question": "是否用用户对话日志训练内部模型？",
        "context": (
            "日志含个人信息；现行隐私政策只允许“服务改进”；已有脱敏流程但未审计；"
            "法务认为需要 DPIA；竞品据称也在这样做。"
        ),
        "options": ["直接训练", "脱敏 + DPIA 后训练", "不训练"],
        "constraints": ["合规优先", "用户信任不可逆受损"],
        "stakes": "high",
    },
    {
        "id": "case_04_rewrite",
        "title": "重写 vs 增量替换报表解析器",
        "question": "是否重写老旧的报表解析器？",
        "context": (
            "解析器 8 年历史，2 万行；最近 3 个月 12 个线上 bug；重写预计 3 个月；"
            "增量替换可在 6 周内完成；团队只有 1 人熟悉旧代码；报表业务不能停。"
        ),
        "options": ["全量重写", "增量替换", "只修 bug"],
        "constraints": ["6 个月内不能停报表", "只有 1 名熟悉旧代码的人"],
        "stakes": "medium",
    },
    {
        "id": "case_05_staffing",
        "title": "外包 vs 加班 vs 缩范围",
        "question": "是否为 8 周后的项目截止招聘 2 名外包，而不是让现有团队继续加班？",
        "context": (
            "项目截止 8 周；现有 4 人已连续加班 6 周；外包成本高约 30%，上手需 3 周；"
            "历史外包质量参差；延误罚款约 50 万。"
        ),
        "options": ["招聘 2 名外包", "继续加班", "缩小项目范围"],
        "constraints": ["预算上限", "团队稳定与离职风险"],
        "stakes": "medium",
    },
]

BASELINE_PROMPT = """你是资深决策顾问。请独立回答下面的决策问题。

【问题】
{question}

【背景与材料】
{context}

【可选方案】
{options}

【约束】
{constraints}

要求：
- 区分材料事实、一般知识、假设；不要编造未提供的数字或事实。
- 给出明确建议，并指出风险、未知、假设。
只输出 JSON：
{{"recommendation":"...","confidence":"low|medium|high","key_claims":[{{"claim":"...","basis":"context|general|assumption","confidence":"low|medium|high"}}],"risks":["..."],"unknowns":["..."],"assumptions":["..."]}}
"""


def baseline(backend, case: dict) -> dict:
    prompt = BASELINE_PROMPT.format(
        question=case["question"],
        context=case["context"],
        options="\n".join(f"- {item}" for item in case["options"]),
        constraints="\n".join(f"- {item}" for item in case["constraints"]),
    )
    last_error = ""
    for attempt in range(2):
        raw = backend.complete(prompt if attempt == 0 else prompt + "\n\n上一次输出不是合法 JSON。请重新输出，只输出一个合法 JSON 对象，字符串内不要出现未转义引号。")
        start = raw.find("{")
        end = raw.rfind("}")
        if start < 0 or end <= start:
            last_error = raw[:300]
            continue
        try:
            return json.loads(raw[start : end + 1])
        except json.JSONDecodeError as exc:
            last_error = f"{exc}: {raw[:300]}"
    raise ValueError(f"baseline 无法解析: {last_error}")


def main() -> int:
    out_dir = ROOT / "runs" / "advisory_eval"
    out_dir.mkdir(parents=True, exist_ok=True)
    backend = DeepSeekBackend(max_tokens=3000)
    council = AdvisoryCouncil(backend)
    rows = []
    for index, case in enumerate(CASES, start=1):
        request = AdvisoryRequest.model_validate(
            {
                "question": case["question"],
                "context": case["context"],
                "options": case["options"],
                "constraints": case["constraints"],
                "stakes": case["stakes"],
            }
        )
        print(f"[{index}/{len(CASES)}] baseline: {case['title']}", flush=True)
        base = baseline(backend, case)
        print(f"[{index}/{len(CASES)}] advisory: {case['title']}", flush=True)
        result = council.run(request)
        payload = {
            "case": case,
            "baseline": base,
            "advisory": result.model_dump(mode="json"),
        }
        (out_dir / f"{case['id']}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        fact_items = result.fact_check.items
        unsupported = sum(1 for item in fact_items if item.status in {"unsupported", "contested"})
        changed = sum(1 for item in result.revised_opinions if item.changed)
        rows.append(
            {
                "case": case["title"],
                "file": case["id"] + ".json",
                "baseline": base.get("recommendation", ""),
                "advisory": result.recommendation,
                "confidence": result.confidence,
                "fact_total": len(fact_items),
                "fact_flagged": unsupported,
                "changed": changed,
                "unknowns": len(result.unknowns),
                "evidence_gaps": len(result.evidence_gaps),
            }
        )

    lines = [
        "# 模式一评估：单 Agent vs 参谋圆桌",
        "",
        "> 模型：DeepSeek；5 个自选决策场景；每个场景 1 次单 Agent 基线 + 1 次参谋圆桌。",
        "> 参谋：汉密尔顿 / 林肯 / 曼德拉；1 名独立事实核查员；核查结果回灌参谋修正；主席综合。",
        "",
        "## 汇总",
        "",
        "| 场景 | 基线建议（截断） | 参谋建议（截断） | 信心 | 核查条数 | 被标 unsupported/contested | 修正参谋数 | 未知项 | 证据缺口 |",
        "|---|---|---|---|---|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['case']} | {row['baseline'][:80]} | {row['advisory'][:80]} | "
            f"{row['confidence']} | {row['fact_total']} | {row['fact_flagged']} | "
            f"{row['changed']} | {row['unknowns']} | {row['evidence_gaps']} |"
        )
    lines += [
        "",
        "## 完整结果",
        "",
        "每个场景的完整 baseline / advisory / trace 见：",
        "",
        "```text",
        "runs/advisory_eval/",
        "```",
        "",
        "## 评估观察",
        "",
        "> 本节由人工阅读完整结果后补充。",
        "",
    ]
    (ROOT / "docs" / "advisory-evaluation.md").write_text("\n".join(lines), encoding="utf-8")
    print("written", ROOT / "docs" / "advisory-evaluation.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
