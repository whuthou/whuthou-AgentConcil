from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from council.parliament_assembler import load_parliament  # noqa: E402
from council.meeting_engine import apply_user_decision  # noqa: E402
from council.meeting_schema import MeetingState  # noqa: E402
from council.structural_extractor import extract_structural_resolution  # noqa: E402
from council.structural_executor import (  # noqa: E402
    ResolutionExecutor,
    StructuralApprovalRequired,
    StructuralResolutionError,
)
from council.structural_schema import StructuralResolution  # noqa: E402


def load_resolution() -> StructuralResolution:
    raw = yaml.safe_load(
        (ROOT / "configs" / "structural_resolutions" / "minimal_meta_fact_checker.yaml").read_text(encoding="utf-8")
    )
    return StructuralResolution.model_validate(raw)


class StructuralTests(unittest.TestCase):
    def test_requires_user_approval(self) -> None:
        resolution = load_resolution()
        parliament = load_parliament(ROOT / "parliaments" / "minimal_meta.yaml")
        executor = ResolutionExecutor()
        self.assertEqual(executor.validate(resolution, parliament), [])
        with self.assertRaises(StructuralApprovalRequired):
            executor.apply(resolution, parliament, user_approved=False)

    def test_apply_adds_fact_checker(self) -> None:
        resolution = load_resolution()
        parliament = load_parliament(ROOT / "parliaments" / "minimal_meta.yaml")
        result = ResolutionExecutor().apply(resolution, parliament, user_approved=True)
        roles = {role.id: role for role in result.new_config.chambers[0].roles}
        self.assertIn("fact_checker", roles)
        self.assertFalse(roles["fact_checker"].voting)
        self.assertTrue(roles["fact_checker"].neutrality)
        self.assertEqual(result.new_config.version, "0.2")
        self.assertEqual(result.new_config.provenance.source, "parliament_resolution")
        self.assertEqual(result.new_config.provenance.resolution_id, "struct-meta-001")
        self.assertTrue(result.new_config.provenance.user_approved)
        self.assertIn("fact_checker", result.diff.summary + str([c.path for c in result.diff.changes]))
        self.assertEqual(result.previous_config.version, "0.1")

    def test_cannot_disable_user_approval(self) -> None:
        resolution = StructuralResolution.model_validate(
            {
                "resolution_id": "bad-001",
                "title": "关闭用户批准",
                "changes": [
                    {
                        "target": "userAuthority.finalApproval",
                        "operation": "assert",
                        "value": False,
                    }
                ],
            }
        )
        parliament = load_parliament(ROOT / "parliaments" / "minimal_meta.yaml")
        problems = ResolutionExecutor().validate(resolution, parliament)
        self.assertTrue(problems)
        with self.assertRaises(StructuralResolutionError):
            ResolutionExecutor().apply(resolution, parliament, user_approved=True)

    def test_extract_from_meta_draft(self) -> None:
        state = MeetingState.model_validate(
            yaml.safe_load((ROOT / "runs" / "minimal_meta_deepseek" / "meeting" / "state.json").read_text(encoding="utf-8"))
        )
        state = apply_user_decision(state, "approve", "test")
        parliament = load_parliament(ROOT / "parliaments" / "minimal_meta.yaml")

        class FakeBackend:
            def complete(self, prompt: str) -> str:
                return __import__("json").dumps(
                    {
                        "resolution_id": "struct-extract-test",
                        "title": "增设事实核查员",
                        "changes": [
                            {
                                "target": "chamber.roles",
                                "operation": "add",
                                "value": {
                                    "id": "fact_checker",
                                    "title": "事实核查员",
                                    "kind": "verification",
                                    "count": 1,
                                    "voting": False,
                                    "neutrality": True,
                                },
                                "rationale": "草案第1条",
                            }
                        ],
                        "requires_user_approval": True,
                    },
                    ensure_ascii=False,
                )

        resolution = extract_structural_resolution(state, parliament, FakeBackend())
        targets = [change.target for change in resolution.changes]
        self.assertIn("chamber.roles", targets)
        self.assertIn("userAuthority.finalApproval", targets)
        self.assertTrue(resolution.requires_user_approval)
        self.assertEqual(resolution.votes["aye"], 3)


if __name__ == "__main__":
    unittest.main()
