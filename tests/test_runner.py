from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from council.meeting_runner import CallableBackend, MeetingRunner  # noqa: E402
from council.meeting_schema import MeetingScenario, MultiChamberScenario  # noqa: E402
from council.multi_chamber_runner import MultiChamberRunner  # noqa: E402
from council.parliament_assembler import load_parliament  # noqa: E402


def fake_llm(prompt: str) -> str:
    if "只输出一个动作：speak" in prompt:
        return json.dumps({"action": "speak", "actor": "x", "text": "我支持有期限的试点，并关注评估与退出机制。"}, ensure_ascii=False)
    if "只输出一个动作：move" in prompt:
        return json.dumps({"action": "move", "actor": "x", "motion": "close_debate", "reason": "进入表决"}, ensure_ascii=False)
    if "只输出一个动作：amend" in prompt:
        return json.dumps(
            {
                "action": "amend",
                "actor": "x",
                "clause_index": 3,
                "text": "试点结束前一个月提交公开评估报告；未达门槛则自动退出；续办须重新表决。",
                "reason": "增加可核验的退出条件。",
            },
            ensure_ascii=False,
        )
    if "只输出一个动作：vote" in prompt:
        target_type = "amendment"
        if "target_type 必须是 draft" in prompt:
            target_type = "draft"
        elif "target_type 必须是 motion" in prompt:
            target_type = "motion"
        return json.dumps(
            {"action": "vote", "actor": "x", "target_type": target_type, "choice": "aye"},
            ensure_ascii=False,
        )
    return json.dumps({"action": "speak", "actor": "x", "text": "继续。"}, ensure_ascii=False)


class RunnerTests(unittest.TestCase):
    def test_automatic_minimal_run(self) -> None:
        scenario = MeetingScenario.model_validate(
            yaml.safe_load((ROOT / "configs" / "meeting_runs" / "minimal_agent_demo.yaml").read_text(encoding="utf-8"))
        )
        parliament = load_parliament(ROOT / "parliaments" / "minimal.yaml")
        backend = CallableBackend(fake_llm)
        with tempfile.TemporaryDirectory() as tmp:
            runner = MeetingRunner(scenario, parliament, backend, out_dir=Path(tmp), max_steps=60)
            state = runner.run()
            self.assertEqual(state.phase, "awaiting_user", state.phase)
            assert state.result is not None
            self.assertEqual(state.result.outcome, "pending_user")
            self.assertGreaterEqual(len(runner.calls), 10)
            self.assertTrue((Path(tmp) / "meeting" / "minutes.md").exists())
            self.assertTrue((Path(tmp) / "agent_calls.jsonl").exists())
            payload = json.loads((Path(tmp) / "meeting" / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(payload["phase"], "awaiting_user")

    def test_automatic_executive_veto(self) -> None:
        scenario = MeetingScenario.model_validate(
            yaml.safe_load((ROOT / "configs" / "meeting_runs" / "executive_micro_demo.yaml").read_text(encoding="utf-8"))
        )
        parliament = load_parliament(ROOT / "parliaments" / "executive_micro.yaml")

        def executive_llm(prompt: str) -> str:
            if "只输出一个动作：vote" in prompt and "target_type 必须是 draft" in prompt and "亚历山大·汉密尔顿" in prompt:
                return json.dumps(
                    {"action": "vote", "actor": "x", "target_type": "draft", "choice": "nay"},
                    ensure_ascii=False,
                )
            return fake_llm(prompt)

        backend = CallableBackend(executive_llm)
        with tempfile.TemporaryDirectory() as tmp:
            runner = MeetingRunner(scenario, parliament, backend, out_dir=Path(tmp), max_steps=60)
            state = runner.run()
            self.assertEqual(state.phase, "completed", state.phase)
            assert state.result is not None
            self.assertEqual(state.result.outcome, "rejected")
            self.assertTrue(any(vote.vetoed for vote in state.votes))
            self.assertTrue(any(vote.veto_holders for vote in state.votes))

    def test_multi_chamber_executive_to_assembly(self) -> None:
        scenario = MultiChamberScenario.model_validate(
            yaml.safe_load((ROOT / "configs" / "meeting_runs" / "un_like_micro_demo.yaml").read_text(encoding="utf-8"))
        )
        parliament = load_parliament(ROOT / "parliaments" / "un_like_micro.yaml")
        backend = CallableBackend(fake_llm)
        with tempfile.TemporaryDirectory() as tmp:
            runner = MultiChamberRunner(scenario, parliament, backend, out_dir=Path(tmp), max_steps_per_chamber=60)
            state = runner.run()
            self.assertEqual(state.phase, "awaiting_user", state.phase)
            self.assertEqual(len(state.chamber_runs), 2)
            self.assertEqual([run.chamber_id for run in state.chamber_runs], ["executive", "assembly"])
            self.assertTrue((Path(tmp) / "minutes.md").exists())
            self.assertTrue((Path(tmp) / "multi_state.json").exists())
            self.assertTrue((Path(tmp) / "executive" / "meeting" / "minutes.md").exists())
            self.assertTrue((Path(tmp) / "assembly" / "meeting" / "minutes.md").exists())

    def test_veto_review_goes_to_assembly(self) -> None:
        scenario = MultiChamberScenario.model_validate(
            yaml.safe_load((ROOT / "configs" / "meeting_runs" / "un_like_micro_demo.yaml").read_text(encoding="utf-8"))
        )
        parliament = load_parliament(ROOT / "parliaments" / "un_like_micro.yaml")

        def veto_then_review(prompt: str) -> str:
            if (
                "只输出一个动作：vote" in prompt
                and "target_type 必须是 draft" in prompt
                and "常任成员" in prompt
                and "亚历山大·汉密尔顿" in prompt
            ):
                return json.dumps(
                    {"action": "vote", "actor": "x", "target_type": "draft", "choice": "nay"},
                    ensure_ascii=False,
                )
            return fake_llm(prompt)

        backend = CallableBackend(veto_then_review)
        with tempfile.TemporaryDirectory() as tmp:
            runner = MultiChamberRunner(scenario, parliament, backend, out_dir=Path(tmp), max_steps_per_chamber=60)
            state = runner.run()
            self.assertEqual(state.phase, "awaiting_user", state.phase)
            self.assertTrue(state.veto_review)
            self.assertEqual(len(state.chamber_runs), 2)
            self.assertTrue(state.chamber_runs[0].vetoed)
            self.assertIn("hamilton", state.chamber_runs[0].veto_holders)
            self.assertTrue((Path(tmp) / "assembly" / "meeting" / "minutes.md").exists())

    def test_multi_chamber_assembly_to_constitutional(self) -> None:
        scenario = MultiChamberScenario.model_validate(
            yaml.safe_load(
                (ROOT / "configs" / "meeting_runs" / "un_like_constitutional_micro.yaml").read_text(encoding="utf-8")
            )
        )
        parliament = load_parliament(ROOT / "parliaments" / "un_like_constitutional_micro.yaml")
        backend = CallableBackend(fake_llm)
        with tempfile.TemporaryDirectory() as tmp:
            runner = MultiChamberRunner(scenario, parliament, backend, out_dir=Path(tmp), max_steps_per_chamber=60)
            state = runner.run()
            self.assertEqual(state.phase, "awaiting_user", state.phase)
            self.assertEqual([run.chamber_id for run in state.chamber_runs], ["assembly", "constitutional"])
            self.assertTrue((Path(tmp) / "constitutional" / "meeting" / "minutes.md").exists())

    def test_full_un_like_15_seats(self) -> None:
        scenario = MultiChamberScenario.model_validate(
            yaml.safe_load((ROOT / "configs" / "meeting_runs" / "un_like_full_demo.yaml").read_text(encoding="utf-8"))
        )
        parliament = load_parliament(ROOT / "parliaments" / "un_like.yaml")
        backend = CallableBackend(fake_llm)
        with tempfile.TemporaryDirectory() as tmp:
            runner = MultiChamberRunner(
                scenario,
                parliament,
                backend,
                out_dir=Path(tmp),
                max_steps_per_chamber=150,
            )
            state = runner.run()
            self.assertEqual(state.phase, "awaiting_user", state.phase)
            self.assertEqual([run.chamber_id for run in state.chamber_runs], ["executive", "assembly"])
            self.assertEqual(state.chamber_runs[0].yes, 15)
            self.assertEqual(state.chamber_runs[1].yes, 15)

    def test_full_un_like_veto_and_review(self) -> None:
        scenario = MultiChamberScenario.model_validate(
            yaml.safe_load((ROOT / "configs" / "meeting_runs" / "un_like_full_demo.yaml").read_text(encoding="utf-8"))
        )
        parliament = load_parliament(ROOT / "parliaments" / "un_like.yaml")

        def veto_backend(prompt: str) -> str:
            if (
                "只输出一个动作：vote" in prompt
                and "target_type 必须是 draft" in prompt
                and "常任成员" in prompt
                and "亚历山大·汉密尔顿" in prompt
            ):
                return json.dumps(
                    {"action": "vote", "actor": "x", "target_type": "draft", "choice": "nay"},
                    ensure_ascii=False,
                )
            return fake_llm(prompt)

        backend = CallableBackend(veto_backend)
        with tempfile.TemporaryDirectory() as tmp:
            runner = MultiChamberRunner(
                scenario,
                parliament,
                backend,
                out_dir=Path(tmp),
                max_steps_per_chamber=150,
            )
            state = runner.run()
            self.assertEqual(state.phase, "awaiting_user", state.phase)
            self.assertTrue(state.veto_review)
            self.assertTrue(state.chamber_runs[0].vetoed)
            self.assertIn("hamilton", state.chamber_runs[0].veto_holders)
            self.assertEqual(len(state.chamber_runs), 2)


if __name__ == "__main__":
    unittest.main()
