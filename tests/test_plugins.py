from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from council.cli import main as cli_main  # noqa: E402
from council.persona_registry import PersonaRegistry, ProceduralRoleRegistry  # noqa: E402
from council.plugin_manifest import (  # noqa: E402
    PluginManifest,
    PluginManifestError,
    load_manifest,
)
from council.plugin_registry import (  # noqa: E402
    PluginRegistry,
    directory_checksum,
)


def write_manifest(root: Path, data: dict) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    path = root / "council.plugin.yaml"
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path


def base_manifest(**overrides):
    data = {
        "id": "council.persona.test",
        "version": "1.0.0",
        "api": "council/1",
        "kind": "persona-pack",
        "name": "测试人物包",
        "provides": {"personas": ["test"], "files": ["personas/*.yaml"]},
        "permissions": ["fs.read:data"],
    }
    data.update(overrides)
    return data


class ManifestTests(unittest.TestCase):
    def test_valid_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "pack"
            path = write_manifest(root, base_manifest())
            manifest = load_manifest(path)
            self.assertEqual(manifest.id, "council.persona.test")
            self.assertEqual(manifest.kind, "persona-pack")
            self.assertEqual(manifest.root, root)

    def test_bad_api_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = write_manifest(Path(tmp) / "pack", base_manifest(api="council/2"))
            with self.assertRaises(PluginManifestError):
                load_manifest(path)

    def test_bad_id_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = write_manifest(Path(tmp) / "pack", base_manifest(id="bad-id"))
            with self.assertRaises(PluginManifestError):
                load_manifest(path)

    def test_code_plugin_requires_entry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = write_manifest(
                Path(tmp) / "pack",
                base_manifest(id="council.backend.test", kind="agent-backend", provides={}),
            )
            with self.assertRaises(PluginManifestError):
                load_manifest(path)

    def test_data_plugin_rejects_entry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = write_manifest(
                Path(tmp) / "pack",
                base_manifest(entry={"python": "x:y"}),
            )
            with self.assertRaises(PluginManifestError):
                load_manifest(path)


class RegistryTests(unittest.TestCase):
    def test_builtin_packs(self) -> None:
        registry = PluginRegistry()
        ids = {record.id for record in registry.list()}
        self.assertIn("council.persona.founding", ids)
        self.assertIn("council.persona.procedural", ids)
        self.assertIn("council.parliament.official", ids)
        self.assertIn("council.scenario.official", ids)
        self.assertEqual(len(registry.persona_files()), 3)
        self.assertTrue(registry.procedural_roles_path().exists())
        self.assertTrue(registry.parliament_path("minimal").exists())
        self.assertTrue(registry.scenario_path("minimal_agent_demo").exists())
        self.assertEqual(registry.validate(), [])

    def test_default_persona_loader_uses_plugins(self) -> None:
        registry = PluginRegistry()
        personas = PersonaRegistry(plugin_registry=registry)
        self.assertEqual(personas.keys(), ["hamilton", "lincoln", "mandela"])
        procedural = ProceduralRoleRegistry(plugin_registry=registry)
        self.assertEqual(
            sorted(procedural.roles),
            ["clerk", "devil_advocate", "expert", "fact_checker", "speaker"],
        )

    def test_conflict_priority_builtin_wins(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            builtin = base / "builtin" / "pack"
            workspace = base / "workspace" / "pack"
            write_manifest(builtin, base_manifest(version="1.0.0"))
            write_manifest(workspace, base_manifest(version="2.0.0"))
            (builtin / "personas").mkdir()
            (workspace / "personas").mkdir()
            (builtin / "personas" / "a.yaml").write_text("- id: a\n", encoding="utf-8")
            (workspace / "personas" / "b.yaml").write_text("- id: b\n", encoding="utf-8")
            registry = PluginRegistry(
                roots=[
                    ("builtin", builtin.parent, 0),
                    ("workspace", workspace.parent, 2),
                ]
            )
            record = registry.get("council.persona.test")
            self.assertEqual(record.source, "builtin")
            self.assertEqual(record.manifest.version, "1.0.0")
            self.assertTrue(registry.conflicts)

    def test_checksum_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.yaml").write_text("a: 1\n", encoding="utf-8")
            before = directory_checksum(root)
            (root / "a.yaml").write_text("a: 2\n", encoding="utf-8")
            after = directory_checksum(root)
            self.assertNotEqual(before, after)

    def test_lock_roundtrip(self) -> None:
        registry = PluginRegistry()
        with tempfile.TemporaryDirectory() as tmp:
            lock = registry.write_lock(Path(tmp) / "council.lock.yaml")
            self.assertEqual(registry.verify_lock(lock), [])


class PluginCliTests(unittest.TestCase):
    def test_plugin_list(self) -> None:
        self.assertEqual(cli_main(["plugin", "list"]), 0)

    def test_plugin_validate(self) -> None:
        self.assertEqual(cli_main(["plugin", "validate"]), 0)

    def test_plugin_path(self) -> None:
        self.assertEqual(cli_main(["plugin", "path", "--kind", "parliament", "--name", "minimal"]), 0)


if __name__ == "__main__":
    unittest.main()
