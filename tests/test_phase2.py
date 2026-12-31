from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from council.contracts import TallyContext, TallyResult  # noqa: E402
from council.cli import main as cli_main  # noqa: E402
from council.meeting_engine import MeetingEngine  # noqa: E402
from council.meeting_minutes import write_run  # noqa: E402
from council.meeting_schema import MeetingScenario, ScenarioAction  # noqa: E402
from council.parliament_assembler import load_parliament  # noqa: E402
from council.plugin_registry import PluginRegistry  # noqa: E402
from council.plugin_runtime import PluginRuntime, activate_plugins  # noqa: E402


def load_scenario() -> tuple[MeetingScenario, object]:
    scenario = MeetingScenario.model_validate(
        yaml.safe_load((ROOT / "configs" / "meeting_runs" / "minimal_agent_demo.yaml").read_text(encoding="utf-8"))
    )
    return scenario, load_parliament(ROOT / "parliaments" / "minimal.yaml")


class RejectAllPolicy:
    name = "reject-all"

    def tally(self, vote, rule, context: TallyContext) -> TallyResult:
        return TallyResult(
            yes=sum(1 for choice in vote.choices.values() if choice == "aye"),
            no=sum(1 for choice in vote.choices.values() if choice == "nay"),
            abstain=sum(1 for choice in vote.choices.values() if choice == "abstain"),
            passed=False,
            note="测试策略：全部否决",
        )


class CustomRenderer:
    name = "custom"

    def render_minutes(self, state) -> str:
        return f"# CUSTOM {state.topic}\n"


class TallyPolicyTests(unittest.TestCase):
    def test_custom_policy_is_used(self) -> None:
        scenario, parliament = load_scenario()
        engine = MeetingEngine(scenario, parliament, tally_policy=RejectAllPolicy())
        engine.execute(ScenarioAction(action="open"))
        engine.execute(ScenarioAction(action="adopt_agenda"))
        engine.execute(ScenarioAction(action="move", actor="hamilton", motion="close_debate"))
        for actor in ["lincoln", "hamilton", "mandela"]:
            engine.execute(ScenarioAction(action="vote", actor=actor, choice="aye"))
        engine.execute(ScenarioAction(action="close_vote", target_type="motion"))
        motion = engine.state.motions[-1]
        self.assertEqual(motion.status, "rejected")
        vote = engine.state.votes[-1]
        self.assertFalse(vote.passed)
        self.assertEqual(vote.note, "测试策略：全部否决")


class RendererTests(unittest.TestCase):
    def test_write_run_uses_renderer(self) -> None:
        scenario, parliament = load_scenario()
        engine = MeetingEngine(scenario, parliament)
        engine.execute(ScenarioAction(action="open"))
        with tempfile.TemporaryDirectory() as tmp:
            write_run(Path(tmp), engine.state, renderer=CustomRenderer())
            minutes = (Path(tmp) / "minutes.md").read_text(encoding="utf-8")
            self.assertTrue(minutes.startswith("# CUSTOM"))


class RuntimeTests(unittest.TestCase):
    def test_builtin_runtime_activates(self) -> None:
        runtime = activate_plugins()
        runtime.require_ok()
        self.assertIn("deepseek", runtime.backends)
        self.assertIn("scripted", runtime.backends)
        self.assertIn("default", runtime.policies)
        self.assertIn("markdown", runtime.renderers)
        backend = runtime.create_backend("scripted", responder=lambda prompt: '{"action":"speak","actor":"x","text":"ok"}')
        self.assertIn("ok", backend.complete("prompt"))

    def test_workspace_code_plugin_disabled_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pack = Path(tmp) / "plugins" / "policy-test"
            pack.mkdir(parents=True)
            manifest = {
                "id": "council.policy.test",
                "version": "1.0.0",
                "api": "council/1",
                "kind": "policy-pack",
                "name": "测试策略",
                "provides": {"policies": ["test"]},
                "entry": {"python": "council.plugin_impls.policy_default:register"},
            }
            (pack / "council.plugin.yaml").write_text(yaml.safe_dump(manifest, allow_unicode=True), encoding="utf-8")
            registry = PluginRegistry(roots=[("workspace", Path(tmp) / "plugins", 2)])
            disabled = PluginRuntime(registry).activate()
            self.assertTrue(disabled.errors)
            self.assertFalse(disabled.loaded[0].active)

            enabled = PluginRuntime(registry, allow_code=True).activate()
            enabled.require_ok()
            self.assertTrue(enabled.loaded[0].active)
            self.assertIn("default", enabled.policies)

    def test_plugin_runtime_policy_and_renderer(self) -> None:
        runtime = activate_plugins()
        runtime.require_ok()
        self.assertEqual(runtime.get_policy("default").name, "default")
        scenario, parliament = load_scenario()
        state = MeetingEngine(scenario, parliament).state
        text = runtime.get_renderer("markdown").render_minutes(state)
        self.assertIn(scenario.topic, text)

    def test_cli_scripted_backend_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rc = cli_main(
                [
                    "meeting",
                    "auto",
                    "--scenario",
                    str(ROOT / "configs" / "meeting_runs" / "minimal_agent_demo.yaml"),
                    "--out",
                    tmp,
                    "--backend",
                    "scripted",
                    "--max-steps",
                    "80",
                ]
            )
            self.assertEqual(rc, 0)
            state = json.loads((Path(tmp) / "meeting" / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(state["phase"], "awaiting_user")


if __name__ == "__main__":
    unittest.main()
