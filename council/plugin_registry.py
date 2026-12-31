"""插件发现与数据解析（Phase 0/1）。

只做：扫描 `council.plugin.yaml`、解析 manifest、解析数据文件、生成/校验锁文件。
不执行代码插件；代码插件在 Phase 2 接入。
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Iterable

import yaml

from .plugin_manifest import (
    DATA_KINDS,
    PLUGIN_MANIFEST_NAME,
    PluginManifest,
    PluginManifestError,
    load_manifest,
    manifest_to_dict,
)

BUILTIN_PLUGIN_ROOT = Path(__file__).resolve().parent / "plugins"
WORKSPACE_PLUGIN_ROOT = Path.cwd() / "plugins"
INSTALLED_PLUGIN_ROOT = Path.cwd() / ".council" / "plugins"


class PluginRegistryError(ValueError):
    """插件注册表错误。"""


@dataclass(frozen=True)
class PluginRecord:
    manifest: PluginManifest
    root: Path
    source: str
    priority: int

    @property
    def id(self) -> str:
        return self.manifest.id

    @property
    def kind(self) -> str:
        return self.manifest.kind


@dataclass
class PluginScan:
    plugins: dict[str, PluginRecord] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)


def _default_roots() -> list[tuple[str, Path, int]]:
    return [
        ("builtin", BUILTIN_PLUGIN_ROOT, 0),
        ("installed", INSTALLED_PLUGIN_ROOT, 1),
        ("workspace", WORKSPACE_PLUGIN_ROOT, 2),
    ]


def _iter_plugin_dirs(root: Path) -> Iterable[Path]:
    if not root.exists():
        return []
    found: list[Path] = []
    if (root / PLUGIN_MANIFEST_NAME).exists():
        found.append(root)
    try:
        children = sorted(root.iterdir())
    except OSError:
        return found
    for child in children:
        if child.is_dir() and (child / PLUGIN_MANIFEST_NAME).exists():
            found.append(child)
    return found


def scan_plugins(
    roots: Iterable[tuple[str, Path, int]] | None = None,
) -> PluginScan:
    scan = PluginScan()
    for source, root, priority in (roots or _default_roots()):
        for plugin_dir in _iter_plugin_dirs(Path(root)):
            try:
                manifest = load_manifest(plugin_dir)
            except PluginManifestError as exc:
                scan.errors.append(f"{source}:{plugin_dir}: {exc}")
                continue
            record = PluginRecord(manifest=manifest, root=plugin_dir, source=source, priority=priority)
            existing = scan.plugins.get(manifest.id)
            if existing is not None:
                if priority < existing.priority:
                    scan.conflicts.append(
                        f"插件 {manifest.id} 在 {source} 覆盖了 {existing.source} 的版本 "
                        f"({manifest.version} > {existing.manifest.version})"
                    )
                    scan.plugins[manifest.id] = record
                elif priority == existing.priority:
                    scan.errors.append(f"插件 id 冲突（同优先级）: {manifest.id}")
                else:
                    scan.conflicts.append(
                        f"忽略 {source} 的 {manifest.id} {manifest.version}；"
                        f"已由 {existing.source} 的同 id 插件提供"
                    )
                continue
            scan.plugins[manifest.id] = record
    return scan


class PluginRegistry:
    def __init__(self, roots: Iterable[tuple[str, Path, int]] | None = None) -> None:
        self.roots = list(roots) if roots is not None else _default_roots()
        self.scan = scan_plugins(self.roots)
        self.plugins = self.scan.plugins
        self.errors = list(self.scan.errors)
        self.conflicts = list(self.scan.conflicts)

    # -- 查询 ---------------------------------------------------------

    def list(self, kind: str | None = None) -> list[PluginRecord]:
        records = sorted(self.plugins.values(), key=lambda item: item.id)
        if kind:
            records = [record for record in records if record.kind == kind]
        return records

    def get(self, plugin_id: str) -> PluginRecord:
        try:
            return self.plugins[plugin_id]
        except KeyError as exc:
            raise PluginRegistryError(f"未知插件: {plugin_id!r}；可用: {sorted(self.plugins)}") from exc

    def require_ok(self) -> None:
        if self.errors:
            raise PluginRegistryError("插件注册表存在问题:\n" + "\n".join(self.errors))

    # -- 数据解析 -----------------------------------------------------

    def _data_files(self, record: PluginRecord, subdir: str | None = None) -> list[Path]:
        root = record.root
        if subdir:
            base = root / subdir
            if base.exists():
                return sorted(base.rglob("*.yaml"))
        files: list[Path] = []
        for pattern in record.manifest.provides.get("files", []):
            files.extend(sorted(root.glob(pattern)))
        if files:
            return files
        return sorted(root.rglob("*.yaml"))

    def persona_files(self) -> list[Path]:
        files: list[Path] = []
        for record in self.list("persona-pack"):
            provides = record.manifest.provides
            if "personas" not in provides and not (record.root / "personas").exists():
                continue
            if (record.root / "personas").exists():
                files.extend(sorted((record.root / "personas").glob("*.yaml")))
            else:
                files.extend(self._data_files(record, "personas"))
        return sorted(set(files))

    def procedural_roles_path(self) -> Path | None:
        for record in self.list("persona-pack"):
            provides = record.manifest.provides
            if "procedural_roles" in provides:
                candidate = record.root / "procedural" / "roles.yaml"
                if candidate.exists():
                    return candidate
                files = self._data_files(record, "procedural")
                if files:
                    return files[0]
        for record in self.list("persona-pack"):
            candidate = record.root / "procedural" / "roles.yaml"
            if candidate.exists():
                return candidate
        return None

    def _named_data_path(self, kind: str, name: str, subdir: str) -> Path | None:
        for record in self.list(kind):
            candidate = record.root / subdir / f"{name}.yaml"
            if candidate.exists():
                return candidate
            base = record.root / subdir
            if not base.exists():
                continue
            for path in sorted(base.glob("*.yaml")):
                if path.stem == name:
                    return path
        return None

    def parliament_path(self, name: str) -> Path:
        path = self._named_data_path("parliament-pack", name, "parliaments")
        if path is None:
            raise PluginRegistryError(f"找不到议会包数据: {name!r}")
        return path

    def scenario_path(self, name: str) -> Path:
        path = self._named_data_path("scenario-pack", name, "scenarios")
        if path is None:
            raise PluginRegistryError(f"找不到场景包数据: {name!r}")
        return path

    # -- 锁文件 -------------------------------------------------------

    def lock_data(self) -> dict:
        return {
            "api": "council/1",
            "plugins": [
                {
                    "id": record.id,
                    "version": record.manifest.version,
                    "kind": record.kind,
                    "checksum": directory_checksum(record.root),
                }
                for record in self.list()
            ],
        }

    def write_lock(self, path: Path | str = "council.lock.yaml") -> Path:
        target = Path(path)
        target.write_text(
            yaml.safe_dump(self.lock_data(), allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
        return target

    def verify_lock(self, path: Path | str = "council.lock.yaml") -> list[str]:
        target = Path(path)
        if not target.exists():
            return [f"锁文件不存在: {target}"]
        raw = yaml.safe_load(target.read_text(encoding="utf-8")) or {}
        locked = {item["id"]: item for item in raw.get("plugins", []) if isinstance(item, dict) and "id" in item}
        problems: list[str] = []
        for plugin_id, record in self.plugins.items():
            if plugin_id not in locked:
                problems.append(f"锁文件缺少插件: {plugin_id}")
                continue
            if locked[plugin_id].get("version") != record.manifest.version:
                problems.append(
                    f"版本不一致: {plugin_id} 锁定 {locked[plugin_id].get('version')}，"
                    f"实际 {record.manifest.version}"
                )
            expected = locked[plugin_id].get("checksum")
            if expected and expected != directory_checksum(record.root):
                problems.append(f"校验和不一致: {plugin_id}")
        for plugin_id in locked:
            if plugin_id not in self.plugins:
                problems.append(f"锁文件包含未安装插件: {plugin_id}")
        return problems

    def describe(self) -> list[dict]:
        return [
            {
                **manifest_to_dict(record.manifest),
                "root": str(record.root),
                "source": record.source,
            }
            for record in self.list()
        ]

    def validate(self) -> list[str]:
        """校验 manifest 与数据文件是否齐全（不执行代码插件）。"""
        problems = list(self.errors)
        for record in self.list():
            manifest = record.manifest
            if manifest.kind not in DATA_KINDS:
                continue
            for pattern in manifest.provides.get("files", []):
                if not any(record.root.glob(pattern)):
                    problems.append(f"{record.id}: provides.files 没有匹配文件: {pattern}")
            if manifest.kind == "persona-pack":
                if not (record.root / "personas").exists() and not (record.root / "procedural").exists():
                    # 允许仅通过 provides.files 声明的包，但给出提示
                    if not manifest.provides.get("files"):
                        problems.append(f"{record.id}: persona-pack 没有 personas/ 或 procedural/ 目录")
        return problems


def directory_checksum(root: Path) -> str:
    digest = hashlib.sha256()
    if not root.exists():
        return ""
    for path in sorted(root.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        rel = path.relative_to(root).as_posix()
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return "sha256:" + digest.hexdigest()


@lru_cache(maxsize=1)
def default_registry() -> PluginRegistry:
    return PluginRegistry()


__all__ = [
    "BUILTIN_PLUGIN_ROOT",
    "INSTALLED_PLUGIN_ROOT",
    "WORKSPACE_PLUGIN_ROOT",
    "PluginRecord",
    "PluginRegistry",
    "PluginRegistryError",
    "PluginScan",
    "default_registry",
    "directory_checksum",
    "scan_plugins",
]
