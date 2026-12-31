from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from council.advisory import AdvisoryCouncil  # noqa: E402
from council.advisory_schema import AdvisoryRequest  # noqa: E402
from council.meeting_runner import CallableBackend  # noqa: E402


class RecordingBackend:
    def __init__(self) -> None:
        self.prompts: list[str] = []

    def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if "【你的初稿】" in prompt:
            return json.dumps(
                {
                    "changed": True,
                    "reason": "核查指出工期没有依据",
                    "final_recommendation": "先做两周估算，再决定是否启动",
                    "remaining_disagreements": ["是否值得先投入估算成本"],
                    "confidence": "medium",
                },
                ensure_ascii=False,
            )
        if "独立事实核查员" in prompt:
            return json.dumps(
                {
                    "items": [
                        {
                            "claim": "项目需要 6 个月",
                            "status": "unsupported",
                            "note": "材料没有给出工期依据",
                            "correction": "工期未知，需先估算",
                            "evidence_ids": ["E1"],
                        }
                    ],
                    "evidence_gaps": ["缺少工期估算"],
                    "summary": "有一条关键 claim 无法由材料支持",
                    "reliability": "medium",
                },
                ensure_ascii=False,
            )
        if "中立的参谋圆桌主席" in prompt:
            return json.dumps(
                {
                    "recommendation": "先做两周估算，再决定是否启动",
                    "confidence": "medium",
                    "consensus": "三位参谋都同意先估算",
                    "dissents": ["有人担心估算会拖延决策"],
                    "assumptions": ["团队可以抽出两周"],
                    "unknowns": ["真实工期", "预算上限"],
                    "risks": ["估算后仍可能超支"],
                    "evidence_gaps": ["缺少工期估算"],
                    "next_actions": ["两周估算", "补预算上限"],
                },
                ensure_ascii=False,
            )
        return json.dumps(
            {
                "position": "需要谨慎",
                "recommendation": "先估算再决定",
                "key_claims": [
                    {
                        "claim": "项目需要 6 个月",
                        "basis": "assumption",
                        "confidence": "low",
                    }
                ],
                "risks": ["工期不确定"],
                "unknowns": ["预算"],
                "assumptions": ["团队可用"],
                "confidence": "medium",
            },
            ensure_ascii=False,
        )


class AdvisoryTests(unittest.TestCase):
    def test_request_validation(self) -> None:
        request = AdvisoryRequest.model_validate({"question": "要不要做 X？", "constraints": "预算有限；两个月"})
        self.assertEqual(request.constraints, ["预算有限", "两个月"])
        self.assertEqual(request.evidence, [])
        with_evidence = AdvisoryRequest.model_validate({"question": "Q?", "evidence": "行业报告：增速 15%"})
        self.assertEqual(with_evidence.evidence[0].snippet, "行业报告：增速 15%")

    def test_evidence_pack_reaches_fact_checker(self) -> None:
        backend = RecordingBackend()
        request = AdvisoryRequest.model_validate(
            {
                "question": "是否批准明年的扩张预算？",
                "context": "现有数据不足。",
                "evidence": [
                    {
                        "title": "行业报告",
                        "url": "https://example.test/report",
                        "snippet": "行业增速 15%，但样本只覆盖头部企业。",
                    }
                ],
            }
        )
        result = AdvisoryCouncil(backend).run(request)
        self.assertEqual(result.evidence[0].id, "E1")
        fact_prompts = [prompt for prompt in backend.prompts if "独立事实核查员" in prompt and "待核查 claim" in prompt]
        self.assertTrue(fact_prompts)
        self.assertIn("【外部证据包】", fact_prompts[0])
        self.assertIn("[E1] 行业报告", fact_prompts[0])
        self.assertIn("样本只覆盖头部企业", fact_prompts[0])
        self.assertEqual(result.fact_check.items[0].evidence_ids, ["E1"])

    def test_roundtable_flow(self) -> None:
        backend = RecordingBackend()
        request = AdvisoryRequest.model_validate(
            {
                "question": "是否启动一个 6 个月的重构项目？",
                "context": "现有系统可运行，但维护成本上升；没有工期估算。",
                "options": ["立即启动", "先估算", "不启动"],
                "constraints": ["预算有限"],
            }
        )
        result = AdvisoryCouncil(backend).run(request)
        self.assertEqual(len(result.initial_opinions), 3)
        self.assertEqual(len(result.revised_opinions), 3)
        self.assertEqual(result.fact_check.items[0].status, "unsupported")
        self.assertTrue(result.revised_opinions[0].changed)
        self.assertIn("先做两周估算", result.recommendation)
        stages = [item["stage"] for item in result.trace]
        self.assertEqual(stages.count("initial"), 3)
        self.assertEqual(stages.count("revision"), 3)
        self.assertIn("fact_check", stages)
        self.assertIn("chair", stages)
        revision_prompts = [prompt for prompt in backend.prompts if "【你的初稿】" in prompt]
        self.assertEqual(len(revision_prompts), 3)
        self.assertTrue(all("独立事实核查员" in prompt for prompt in revision_prompts))


if __name__ == "__main__":
    unittest.main()
