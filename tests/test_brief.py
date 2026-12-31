from __future__ import annotations

import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from council.brief_builder import apply_brief, brief_draft_source  # noqa: E402
from council.brief_schema import MeetingBrief  # noqa: E402
from council.meeting_schema import MeetingScenario, MultiChamberScenario  # noqa: E402


class BriefTests(unittest.TestCase):
    def test_constraints_split(self) -> None:
        brief = MeetingBrief.model_validate(
            {
                "topic": "是否为 AI 立法",
                "constraints": "预算不超过 10 亿；不得侵犯隐私\n必须公开",
            }
        )
        self.assertEqual(brief.constraints, ["预算不超过 10 亿", "不得侵犯隐私", "必须公开"])

    def test_apply_to_single_scenario(self) -> None:
        raw = yaml.safe_load((ROOT / "configs" / "meeting_runs" / "minimal_agent_demo.yaml").read_text(encoding="utf-8"))
        template = MeetingScenario.model_validate(raw)
        brief = MeetingBrief.model_validate(
            {
                "topic": "是否允许在公共场所使用人脸识别？",
                "background": "某市计划在地铁部署人脸识别。",
                "direction": "重点讨论隐私、误判与救济。",
                "position": "我倾向于严格限制。",
                "constraints": "必须保留人工复核",
                "red_lines": "不得用于实时追踪",
                "draft": "第一条 仅允许在入口进行 1:1 核验。\n第二条 必须提供人工复核。",
            }
        )
        scenario = apply_brief(template, brief)
        self.assertIsInstance(scenario, MeetingScenario)
        self.assertEqual(scenario.topic, brief.topic)
        self.assertEqual(len(scenario.draft.clauses), 2)
        self.assertNotIn("图书馆", "\n".join(scenario.draft.clauses))
        self.assertIn("用户初步意见", scenario.background)
        self.assertEqual(brief_draft_source(brief), "user_draft")

    def test_apply_to_multi_scenario(self) -> None:
        raw = yaml.safe_load((ROOT / "configs" / "meeting_runs" / "un_like_micro_demo.yaml").read_text(encoding="utf-8"))
        template = MultiChamberScenario.model_validate(raw)
        brief = MeetingBrief.model_validate({"topic": "是否改革议会席位？", "direction": "先讨论门槛，再讨论席位。"})
        scenario = apply_brief(template, brief)
        self.assertIsInstance(scenario, MultiChamberScenario)
        self.assertEqual(scenario.topic, brief.topic)
        self.assertTrue(scenario.draft.clauses)
        self.assertEqual(brief_draft_source(brief), "brief_fallback")
        self.assertEqual(len(scenario.chambers), 2)


if __name__ == "__main__":
    unittest.main()
