"""角色原型注册表：加载 YAML 数据、解析党派变体、深度合并。"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any, Iterable

import yaml

DATA_DIR = Path(__file__).resolve().parent / "data"


class RegistryError(ValueError):
    """角色库数据错误。"""


def deep_merge(base: Any, override: Any) -> Any:
    """递归合并 dict；list 与标量由 override 整体替换。"""
    if isinstance(base, dict) and isinstance(override, dict):
        merged = dict(base)
        for key, value in override.items():
            if key in merged:
                merged[key] = deep_merge(merged[key], value)
            else:
                merged[key] = deepcopy(value)
        return merged
    return deepcopy(override)


class Registry:
    """所有内置原型的数据入口。

    条目格式（YAML list）：
        - key: hamilton
          kind: historical
          role: member
          ...
    党派条目额外包含 base 与 variants。
    """

    def __init__(self, data_dir: Path | str | None = None) -> None:
        self.data_dir = Path(data_dir) if data_dir else DATA_DIR
        self.entries: dict[str, dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        if not self.data_dir.exists():
            raise RegistryError(f"角色数据目录不存在: {self.data_dir}")
        files = sorted(self.data_dir.glob("*.yaml"))
        if not files:
            raise RegistryError(f"角色数据目录里没有 YAML: {self.data_dir}")
        for path in files:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
            if raw is None:
                continue
            if not isinstance(raw, list):
                raise RegistryError(f"{path.name} 顶层必须是 list")
            for entry in raw:
                if not isinstance(entry, dict):
                    raise RegistryError(f"{path.name} 中存在非 dict 条目")
                key = entry.get("key")
                if not key:
                    raise RegistryError(f"{path.name} 中存在缺少 key 的条目")
                if key in self.entries:
                    raise RegistryError(f"重复的角色 key: {key}（{path.name}）")
                self.entries[key] = entry

    # -- 查询 ---------------------------------------------------------

    def keys(self) -> list[str]:
        return sorted(self.entries)

    def get_raw(self, key: str) -> dict[str, Any]:
        try:
            return deepcopy(self.entries[key])
        except KeyError as exc:
            raise RegistryError(f"未知角色原型: {key!r}；可用: {self.keys()}") from exc

    def list_by_kind(self, kind: str | None = None) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for key in self.keys():
            entry = self.entries[key]
            if kind and entry.get("kind") != kind:
                continue
            base = entry.get("base") or {}
            rows.append(
                {
                    "key": key,
                    "kind": entry.get("kind", ""),
                    "name": entry.get("name") or base.get("name", ""),
                    "faction": entry.get("faction") or base.get("faction", ""),
                    "tagline": entry.get("tagline") or base.get("tagline", ""),
                    "variants": sorted((entry.get("variants") or {}).keys()),
                    "keywords": entry.get("keywords", []),
                }
            )
        return rows

    def resolve(self, key: str, variant: str | None = None) -> dict[str, Any]:
        """解析一个原型为扁平 dict。

        - 普通条目：直接返回（去掉元数据 key）。
        - 党派条目：base + variants[variant]（若指定）+ 顶层元数据。
        """
        entry = self.get_raw(key)
        entry.pop("key", None)

        if "base" not in entry:
            if variant:
                raise RegistryError(f"{key} 不是党派条目，不能指定 variant={variant!r}")
            return entry

        base = entry.pop("base") or {}
        variants = entry.pop("variants", {}) or {}
        if variant:
            if variant not in variants:
                raise RegistryError(
                    f"{key} 没有 variant={variant!r}；可用: {sorted(variants)}"
                )
            base = deep_merge(base, variants[variant])
        elif variants:
            # 未显式指定时使用 base，不擅自选择某个变体。
            pass

        # 顶层剩余字段（name / faction / disclaimer 等）覆盖 base。
        return deep_merge(base, entry)

    def resolve_many(self, specs: Iterable[tuple[str, str | None]]) -> list[dict[str, Any]]:
        return [self.resolve(key, variant) for key, variant in specs]
