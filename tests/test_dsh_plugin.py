from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class DshPluginPackageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.package = ROOT / "packages" / "council-dsh"

    def test_manifest_and_patch(self) -> None:
        package = json.loads((self.package / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(package["name"], "@local/council-dsh")
        self.assertEqual(package["dsh"]["bundle"]["patch"], "./cordis.patch.yml")
        self.assertEqual(package["dsh"]["client"]["platform"], "web")
        self.assertIn("./client", package["exports"])
        self.assertIn("client.js", package["files"])
        patch = yaml.safe_load((self.package / "cordis.patch.yml").read_text(encoding="utf-8"))
        row = patch[0]["insert"][0]
        self.assertEqual(row["id"], "council-dsh")
        self.assertEqual(row["name"], "@local/council-dsh")
        self.assertIn("councilRoot", row["config"])

    def test_client_registers_panel(self) -> None:
        client = (self.package / "client.js").read_text(encoding="utf-8")
        self.assertIn("sidebar.panellist", client)
        self.assertIn('name: "main", key: "council"', client)
        self.assertIn("/council-api", client)
        self.assertIn("x-council-user-action", client)

    def test_display_resources(self) -> None:
        for locale in ("en.json", "zh-CN.json"):
            data = json.loads((self.package / "locale" / locale).read_text(encoding="utf-8"))
            self.assertTrue(data["meta"]["title"])
            self.assertTrue(data["meta"]["description"])
        icon = (self.package / "icon.svg").read_text(encoding="utf-8")
        self.assertIn("<svg", icon)

    def test_tool_names_present(self) -> None:
        source = (self.package / "index.js").read_text(encoding="utf-8")
        for name in (
            "council_advise",
            "council_meeting_create",
            "council_meeting_start",
            "council_meeting_status",
            "council_meeting_minutes",
            "council_meeting_list",
            "council_meeting_decide",
        ):
            self.assertIn(name, source)


if __name__ == "__main__":
    unittest.main()
