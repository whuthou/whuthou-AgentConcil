from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def _run_bridge(*args: str) -> subprocess.CompletedProcess:
    result = subprocess.run(
        [sys.executable, "-m", "council.bridge", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    if result.returncode != 0:
        raise AssertionError(f"bridge failed: {result.stderr}\n{result.stdout}")
    return result


def bridge(*args: str) -> dict:
    text = _run_bridge(*args).stdout.strip()
    if not text:
        return {}
    return json.loads(text)


def bridge_text(*args: str) -> str:
    return _run_bridge(*args).stdout


class BridgeTests(unittest.TestCase):
    def test_single_create_start_status_decide(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "single"
            created = bridge(
                "create",
                "--scenario",
                "minimal_agent_demo",
                "--out",
                str(run_dir),
                "--backend",
                "scripted",
            )
            self.assertEqual(created["kind"], "single")
            self.assertEqual(bridge("status", "--run", str(run_dir))["phase"], "created")
            started = bridge("start", "--run", str(run_dir))
            self.assertEqual(started["phase"], "awaiting_user")
            status = bridge("status", "--run", str(run_dir))
            self.assertEqual(status["phase"], "awaiting_user")
            self.assertEqual(status["yes"], 3)
            minutes = bridge_text("minutes", "--run", str(run_dir))
            self.assertIn("社区图书馆", minutes)
            inspected = bridge("inspect", "--run", str(run_dir))
            self.assertIn("state", inspected)
            decided = bridge("decide", "--run", str(run_dir), "--decision", "approve", "--reason", "测试")
            self.assertEqual(decided["outcome"], "adopted")
            self.assertEqual(bridge("status", "--run", str(run_dir))["outcome"], "adopted")
            deleted = bridge("delete", "--run", str(run_dir))
            self.assertTrue(deleted["deleted"])
            self.assertFalse(run_dir.exists())

    def test_multi_create_start_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "multi"
            bridge(
                "create",
                "--scenario",
                "un_like_micro_demo",
                "--out",
                str(run_dir),
                "--backend",
                "scripted",
            )
            started = bridge("start", "--run", str(run_dir))
            self.assertEqual(started["phase"], "awaiting_user")
            status = bridge("status", "--run", str(run_dir))
            self.assertEqual(status["kind"], "multi")
            self.assertEqual([run["chamber_id"] for run in status["chambers"]], ["executive", "assembly"])
            inspected = bridge("inspect", "--run", str(run_dir))
            self.assertIsNotNone(inspected.get("multiState"))
            decided = bridge("decide", "--run", str(run_dir), "--decision", "reject", "--reason", "测试")
            self.assertEqual(decided["outcome"], "rejected")
            self.assertEqual(bridge("status", "--run", str(run_dir))["outcome"], "rejected")

    def test_create_with_brief(self) -> None:
        brief = {
            "topic": "是否允许在公共场所使用人脸识别？",
            "background": "某市计划在地铁部署人脸识别。",
            "direction": "重点讨论隐私、误判与救济。",
            "position": "我倾向于严格限制。",
            "draft": "第一条 仅允许在入口进行 1:1 核验。\n第二条 必须提供人工复核。",
        }
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "briefed"
            created = bridge(
                "create",
                "--scenario",
                "minimal_agent_demo",
                "--out",
                str(run_dir),
                "--brief-json",
                json.dumps(brief, ensure_ascii=False),
                "--backend",
                "scripted",
            )
            self.assertEqual(created["topic"], brief["topic"])
            self.assertEqual(created["draftSource"], "user_draft")
            generated = yaml.safe_load((run_dir / "scenario.yaml").read_text(encoding="utf-8"))
            self.assertEqual(generated["topic"], brief["topic"])
            self.assertIn("1:1 核验", "\n".join(generated["draft"]["clauses"]))
            self.assertNotIn("图书馆", "\n".join(generated["draft"]["clauses"]))


if __name__ == "__main__":
    unittest.main()
