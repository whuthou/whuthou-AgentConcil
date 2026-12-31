from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from council.parliament_assembler import (  # noqa: E402
    assemble,
    diff_parliaments,
    load_parliament,
    load_request,
    validate_parliament,
)
from council.parliament_schema import ChamberRequest, ParliamentRequest, TrackRequest  # noqa: E402


class PresetTests(unittest.TestCase):
    def test_minimal_preset(self) -> None:
        config, report = assemble(ParliamentRequest(id="min", preset="minimal", name="Minimal"))
        self.assertIsNotNone(config)
        assert config is not None
        self.assertTrue(report.ok, report.render())
        self.assertEqual([chamber.id for chamber in config.chambers], ["plenary"])
        self.assertEqual(config.tracks[0].agenda_types, ["open", "decision", "emergency"])

    def test_un_like_preset(self) -> None:
        config, report = assemble(ParliamentRequest(id="un", preset="un_like", name="UN-like"))
        self.assertIsNotNone(config)
        assert config is not None
        self.assertTrue(report.ok, report.render())
        self.assertEqual({chamber.id for chamber in config.chambers}, {"assembly", "executive", "constitutional"})
        executive = config.chamber("executive")
        assert executive is not None
        self.assertTrue(executive.voting.substantive.veto and executive.voting.substantive.veto.enabled)
        self.assertIn("permanent_member", executive.voting.substantive.veto.holders)
        meta_track = config.track_for("meta")
        assert meta_track is not None
        self.assertTrue(meta_track.user_approval)
        self.assertIn("constitutional", meta_track.chambers)

    def test_request_overrides_voting_rule(self) -> None:
        request = ParliamentRequest(
            id="override",
            preset="minimal",
            chambers=[
                ChamberRequest(
                    module="minimal_plenary",
                    overrides={"voting": {"substantive": {"threshold": "two_thirds"}}},
                )
            ],
        )
        config, report = assemble(request)
        self.assertIsNotNone(config)
        assert config is not None
        self.assertTrue(report.ok, report.render())
        self.assertEqual(config.chambers[0].voting.substantive.threshold, "two_thirds")

    def test_invalid_track_reference(self) -> None:
        request = ParliamentRequest(
            id="bad-track",
            preset="un_like",
            tracks=[
                TrackRequest(module="assembly_track"),
                TrackRequest(module="executive_track"),
                TrackRequest(module="constitutional_track", overrides={"chambers": ["missing"]}),
            ],
        )
        config, report = assemble(request)
        self.assertIsNotNone(config)
        self.assertTrue(any(issue.code == "track-chamber-missing" for issue in report.errors), report.render())


class DiffTests(unittest.TestCase):
    def test_diff_between_presets(self) -> None:
        minimal, _ = assemble(ParliamentRequest(id="min", preset="minimal"))
        un_like, _ = assemble(ParliamentRequest(id="un", preset="un_like"))
        assert minimal is not None and un_like is not None
        diff = diff_parliaments(minimal, un_like)
        self.assertFalse(diff.empty)
        paths = {change.path for change in diff.changes}
        self.assertTrue(any("chambers[executive]" in path for path in paths))
        self.assertTrue(any("tracks[constitutional]" in path for path in paths))

    def test_parliament_resolution_reassembly(self) -> None:
        base = load_parliament(ROOT / "parliaments" / "un_like.yaml")
        request = load_request(ROOT / "configs" / "parliament_requests" / "un_like_reform.yaml")
        config, report = assemble(request)
        self.assertIsNotNone(config)
        assert config is not None
        self.assertTrue(report.ok, report.render())
        self.assertIsNotNone(config.chamber("standing_council"))
        self.assertEqual(config.provenance.source, "parliament_resolution")
        self.assertTrue(config.provenance.user_approved)
        diff = diff_parliaments(base, config)
        self.assertTrue(any(change.path == "chambers[standing_council]" and change.kind == "added" for change in diff.changes))
        self.assertTrue(
            any(change.path == "tracks[constitutional].chambers" and change.kind == "changed" for change in diff.changes)
        )


class ParliamentCliTests(unittest.TestCase):
    def test_assemble_and_validate(self) -> None:
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "minimal.yaml"
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "council",
                    "parliament",
                    "assemble",
                    "--request",
                    "configs/parliament_requests/minimal.yaml",
                    "--out",
                    str(target),
                ],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(target.exists())

            result = subprocess.run(
                [sys.executable, "-m", "council", "parliament", "validate", "--config", str(target)],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("未发现问题", result.stdout)

    def test_presets_json(self) -> None:
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        result = subprocess.run(
            [sys.executable, "-m", "council", "parliament", "presets", "--json"],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertIn("minimal", {row["preset"] for row in payload})
        self.assertIn("un_like", {row["preset"] for row in payload})


if __name__ == "__main__":
    unittest.main()
