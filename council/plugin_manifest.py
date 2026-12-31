"""Council 插件 Manifest（Phase 0）。

数据插件与代码插件都从 `council.plugin.yaml` 声明；本模块只负责解析/校验，
不负责加载代码、不执行插件。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

PLUGIN_MANIFEST_NAME = "council.plugin.yaml"
API_VERSION = "council/1"

PluginKind = Literal[
    "persona-pack",
    "parliament-pack",
    "scenario-pack",
    "agent-backend",
    "policy-pack",
    "renderer",
    "storage",
    "ui",
    "data-bundle",
]

CODE_KINDS = {"agent-backend", "policy-pack", "renderer", "storage", "ui"}
DATA_KINDS = {"persona-pack", "parliament-pack", "scenario-pack", "data-bundle"}

_ID_RE = re.compile(r"^council\.[a-z0-9][a-z0-9._-]*$")
_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")


class PluginRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    council: str = ">=0.5 <1.0"
    plugins: list[str] = Field(default_factory=list)


class PluginEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    python: str | None = None
    dsh: str | None = None


class PluginManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    version: str
    api: str = API_VERSION
    kind: PluginKind
    name: str
    description: str = ""
    license: str = ""
    authors: list[str] = Field(default_factory=list)
    provides: dict[str, list[str]] = Field(default_factory=dict)
    requires: PluginRequirement = Field(default_factory=PluginRequirement)
    permissions: list[str] = Field(default_factory=list)
    entry: PluginEntry | None = None
    checksum: str = ""
    root: Path | None = Field(default=None, exclude=True)

    @field_validator("id")
    @classmethod
    def _validate_id(cls, value: str) -> str:
        value = value.strip()
        if not _ID_RE.match(value):
            raise ValueError("插件 id 必须形如 council.<kind>.<name>，只使用小写字母、数字、点、下划线、短横线")
        return value

    @field_validator("version")
    @classmethod
    def _validate_version(cls, value: str) -> str:
        value = value.strip()
        if not _VERSION_RE.match(value):
            raise ValueError("插件 version 必须是 semver，例如 1.0.0")
        return value

    @field_validator("api")
    @classmethod
    def _validate_api(cls, value: str) -> str:
        value = value.strip()
        if not value.startswith("council/1"):
            raise ValueError(f"当前内核只支持 api={API_VERSION}，收到 {value!r}")
        return value


class PluginManifestError(ValueError):
    """Manifest 读取/校验失败。"""


def load_manifest(path: Path | str) -> PluginManifest:
    target = Path(path)
    if target.is_dir():
        target = target / PLUGIN_MANIFEST_NAME
    if not target.exists():
        raise PluginManifestError(f"找不到插件 Manifest: {target}")
    try:
        raw = yaml.safe_load(target.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise PluginManifestError(f"Manifest YAML 解析失败: {target}: {exc}") from exc
    if not isinstance(raw, dict):
        raise PluginManifestError(f"Manifest 顶层必须是对象: {target}")
    raw["root"] = target.parent
    try:
        manifest = PluginManifest.model_validate(raw)
    except Exception as exc:
        raise PluginManifestError(f"Manifest 校验失败: {target}: {exc}") from exc
    _validate_kind_specific(manifest)
    return manifest


def _validate_kind_specific(manifest: PluginManifest) -> None:
    if manifest.kind in CODE_KINDS and manifest.entry is None:
        raise PluginManifestError(f"代码插件 {manifest.id} 必须声明 entry")
    if manifest.kind in DATA_KINDS and manifest.entry is not None:
        raise PluginManifestError(f"数据插件 {manifest.id} 不应声明 entry")


def manifest_to_dict(manifest: PluginManifest) -> dict[str, Any]:
    data = manifest.model_dump(mode="json", exclude_none=True)
    data.pop("root", None)
    return data
