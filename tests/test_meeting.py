from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from council.meeting_engine import MeetingEngine, MeetingError, apply_user_decision  # noqa: E402
from council.meeting_agent import (  # noqa: E402
    build_action_prompt,
    build_member_plan_prompt,
    parse_member_plan,
    parse_scenario_action,
    plan_actions,
)
from council.meeting_minutes import render_minutes_md  # noqa: E402
from council.meeting_schema import MeetingScenario, ScenarioAction  # noqa: E402
from council.parliament_assembler import load_parliament  # noqa: E402
from council.persona_registry import PersonaRegistry  # noqa: E402


def load_demo() -> tuple[MeetingScenario, object]:
    scenario = MeetingScenario.model_validate(
        yaml.safe_load((ROOT / "configs" / "meeting_runs" / "minimal_demo.yaml").read_text(encoding="utf-8"))
    )
    parliament = load_parliament(ROOT / "parliaments" / "minimal.yaml")
    return scenario, parliament


class MeetingEngineTests(unittest.TestCase):
    def test_minimal_demo_completes(self) -> None:
        scenario, parliament = load_demo()
        engine = MeetingEngine(scenario, parliament)
        state = engine.run()
        self.assertEqual(state.phase, "completed")
        self.assertEqual(state.stage_id, "archive")
        self.assertIsNotNone(state.result)
        assert state.result is not None
        self.assertEqual(state.result.outcome, "adopted")
        self.assertEqual(state.result.draft_version, 1)
        self.assertEqual(len(state.votes), 4)
        self.assertIsNotNone(state.user_decision)
        assert state.user_decision is not None
        self.assertEqual(state.user_decision.decision, "approve")

    def test_minutes_contains_votes_and_result(self) -> None:
        scenario, parliament = load_demo()
        state = MeetingEngine(scenario, parliament).run()
        minutes = render_minutes_md(state)
        self.assertIn("## 表决", minutes)
        self.assertIn("## 结果", minutes)
        self.assertIn("adopted", minutes)
        self.assertIn("amendment_1", minutes)

    def test_invalid_action_marks_failed(self) -> None:
        scenario, parliament = load_demo()
        scenario = scenario.model_copy(deep=True)
        scenario.script = [
            ScenarioAction(action="open"),
            ScenarioAction(action="speak", actor="alice", text="现在还不能发言"),
        ]
        engine = MeetingEngine(scenario, parliament)
        with self.assertRaises(MeetingError):
            engine.run()
        self.assertEqual(engine.state.phase, "failed")

    def test_quorum_failure(self) -> None:
        scenario, parliament = load_demo()
        parliament = parliament.model_copy(deep=True)
        chamber = parliament.chambers[0].model_copy(deep=True)
        chamber.seats.total = 9
        chamber.quorum = 0.6
        parliament.chambers[0] = chamber
        engine = MeetingEngine(scenario, parliament)
        with self.assertRaises(MeetingError):
            engine.open_session()
        self.assertEqual(engine.state.phase, "in_session")

    def test_user_gate_can_reject(self) -> None:
        scenario, parliament = load_demo()
        scenario = scenario.model_copy(deep=True)
        scenario.script = [
            action for action in scenario.script if action.action not in {"user_decision", "archive"}
        ]
        state = MeetingEngine(scenario, parliament).run()
        self.assertEqual(state.phase, "awaiting_user")
        state = apply_user_decision(state, "reject", "成本过高，退回修改")
        self.assertEqual(state.phase, "completed")
        assert state.result is not None
        self.assertEqual(state.result.outcome, "rejected")

    def test_member_plan_prompt_and_parse(self) -> None:
        scenario = MeetingScenario.model_validate(
            yaml.safe_load((ROOT / "configs" / "meeting_runs" / "minimal_agent_demo.yaml").read_text(encoding="utf-8"))
        )
        parliament = load_parliament(ROOT / "parliaments" / "minimal.yaml")
        engine = MeetingEngine(scenario, parliament)
        persona = PersonaRegistry().get("lincoln")
        prompt = build_member_plan_prompt(engine.state, "lincoln", persona)
        self.assertIn("亚伯拉罕·林肯", prompt)
        self.assertIn("当前草案", prompt)
        self.assertIn("opening_statement", prompt)

        plan = parse_member_plan(
            json.dumps(
                {
                    "opening_statement": "支持有期限的试点。",
                    "move_close_debate": True,
                    "amendment": {"clause_index": 1, "text": "周末也开放。", "reason": "覆盖周末需求"},
                    "votes": {"close_debate": "aye", "amendment": "aye", "final": "aye"},
                    "final_statement": "同意。",
                },
                ensure_ascii=False,
            )
        )
        actions = plan_actions(plan, "lincoln")
        self.assertEqual([action.action for action in actions], ["speak", "amend", "move"])
        self.assertEqual(actions[1].clause_index, 1)

    def test_action_prompt_for_stage(self) -> None:
        scenario = MeetingScenario.model_validate(
            yaml.safe_load((ROOT / "configs" / "meeting_runs" / "minimal_agent_demo.yaml").read_text(encoding="utf-8"))
        )
        parliament = load_parliament(ROOT / "parliaments" / "minimal.yaml")
        engine = MeetingEngine(scenario, parliament)
        engine.open_session()
        engine.adopt_agenda()
        persona = PersonaRegistry().get("lincoln")
        prompt = build_action_prompt(engine.state, "lincoln", persona)
        self.assertIn("当前阶段：general_debate", prompt)
        self.assertIn("speak", prompt)
        self.assertIn("close_debate", prompt)
        self.assertIn("只输出一个 JSON 对象", prompt)

        action = parse_scenario_action('{"action":"speak","actor":"lincoln","text":"支持有期限的试点。"}')
        self.assertEqual(action.action, "speak")
        self.assertEqual(action.actor, "lincoln")

    def test_from_state_resume(self) -> None:
        scenario = MeetingScenario.model_validate(
            yaml.safe_load((ROOT / "configs" / "meeting_runs" / "minimal_agent_demo.yaml").read_text(encoding="utf-8"))
        )
        parliament = load_parliament(ROOT / "parliaments" / "minimal.yaml")
        state = MeetingEngine(scenario, parliament).state
        resumed = MeetingEngine.from_state(state, parliament)
        resumed.open_session()
        self.assertEqual(resumed.state.stage_id, "agenda")


class MeetingCliTests(unittest.TestCase):
    def test_meeting_run_and_show(self) -> None:
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "council",
                    "meeting",
                    "run",
                    "--scenario",
                    "configs/meeting_runs/minimal_demo.yaml",
                    "--out",
                    tmp,
                ],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue((Path(tmp) / "state.json").exists())
            self.assertTrue((Path(tmp) / "minutes.md").exists())
            self.assertTrue((Path(tmp) / "events.jsonl").exists())

            result = subprocess.run(
                [sys.executable, "-m", "council", "meeting", "show", "--state", str(Path(tmp) / "state.json")],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("## 结果", result.stdout)

    def test_prompt_and_act_cli(self) -> None:
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "council",
                    "meeting",
                    "run",
                    "--scenario",
                    "configs/meeting_runs/minimal_agent_demo.yaml",
                    "--out",
                    tmp,
                ],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            state_path = str(Path(tmp) / "state.json")

            result = subprocess.run(
                [sys.executable, "-m", "council", "meeting", "prompt", "--state", state_path, "--actor", "lincoln"],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("亚伯拉罕·林肯", result.stdout)
            self.assertIn("opening_statement", result.stdout)

            result = subprocess.run(
                [sys.executable, "-m", "council", "meeting", "act", "--state", state_path, "--stdin"],
                cwd=ROOT,
                env=env,
                input='{"action":"open"}',
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            payload = json.loads(Path(state_path).read_text(encoding="utf-8"))
            self.assertEqual(payload["stage_id"], "agenda")


if __name__ == "__main__":
    unittest.main()
