"""人物内核与程序角色的注册表。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .persona_schema import (
    PersonaCard,
    ProceduralRole,
    SessionBrief,
)
from .plugin_registry import PluginRegistry, default_registry

DATA_DIR = Path(__file__).resolve().parent / "data"
PERSONA_DIR = DATA_DIR / "personas"
PROCEDURAL_ROLES_PATH = DATA_DIR / "procedural" / "roles.yaml"


class PersonaRegistryError(ValueError):
    """人物库数据错误。"""


class PersonaRegistry:
    """加载 data/personas/*.yaml，每个文件是 PersonaCard 的 list。

    默认优先使用插件包中的人物文件；没有插件时回退到内置 data/personas。
    """

    def __init__(
        self,
        personas_dir: Path | str | None = None,
        plugin_registry: PluginRegistry | None = None,
    ) -> None:
        self.plugin_registry = plugin_registry or default_registry()
        self.personas_dir = Path(personas_dir) if personas_dir else PERSONA_DIR
        if personas_dir:
            self.persona_files = sorted(self.personas_dir.glob("*.yaml"))
        else:
            self.persona_files = self.plugin_registry.persona_files()
            if not self.persona_files:
                self.persona_files = sorted(PERSONA_DIR.glob("*.yaml"))
        self.personas: dict[str, PersonaCard] = {}
        self.errors: list[str] = []
        self._load()

    def _load(self) -> None:
        if not self.persona_files:
            raise PersonaRegistryError(f"人物库目录不存在或为空: {self.personas_dir}")
        for path in self.persona_files:
            if not path.exists():
                self.errors.append(f"人物文件不存在: {path}")
                continue
            try:
                raw = yaml.safe_load(path.read_text(encoding="utf-8"))
            except yaml.YAMLError as exc:
                self.errors.append(f"{path.name}: YAML 解析失败: {exc}")
                continue
            if raw is None:
                continue
            if isinstance(raw, dict):
                raw = [raw]
            if not isinstance(raw, list):
                self.errors.append(f"{path.name}: 顶层必须是 list")
                continue
            for entry in raw:
                if not isinstance(entry, dict):
                    self.errors.append(f"{path.name}: 存在非 dict 条目")
                    continue
                try:
                    card = PersonaCard.model_validate(entry)
                except Exception as exc:  # Pydantic ValidationError
                    self.errors.append(f"{path.name}: {entry.get('id', '?')} 校验失败: {exc}")
                    continue
                if card.id in self.personas:
                    self.errors.append(f"重复的人物 id: {card.id}（{path.name}）")
                    continue
                self.personas[card.id] = card

    def keys(self) -> list[str]:
        return sorted(self.personas)

    def get(self, persona_id: str) -> PersonaCard:
        try:
            return self.personas[persona_id]
        except KeyError as exc:
            raise PersonaRegistryError(
                f"未知人物: {persona_id!r}；可用: {self.keys()}"
            ) from exc

    def list(self) -> list[PersonaCard]:
        return [self.personas[key] for key in self.keys()]

    def require_ok(self) -> None:
        if self.errors:
            raise PersonaRegistryError("人物库存在问题:\n" + "\n".join(self.errors))


class ProceduralRoleRegistry:
    def __init__(
        self,
        path: Path | str | None = None,
        plugin_registry: PluginRegistry | None = None,
    ) -> None:
        if path:
            self.path = Path(path)
        else:
            registry = plugin_registry or default_registry()
            self.path = registry.procedural_roles_path() or PROCEDURAL_ROLES_PATH
        self.roles: dict[str, ProceduralRole] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            raise PersonaRegistryError(f"程序角色文件不存在: {self.path}")
        raw = yaml.safe_load(self.path.read_text(encoding="utf-8")) or []
        if not isinstance(raw, list):
            raise PersonaRegistryError(f"{self.path.name} 顶层必须是 list")
        for entry in raw:
            role = ProceduralRole.model_validate(entry)
            if role.id in self.roles:
                raise PersonaRegistryError(f"重复的程序角色 id: {role.id}")
            self.roles[role.id] = role

    def get(self, role_id: str) -> ProceduralRole:
        try:
            return self.roles[role_id]
        except KeyError as exc:
            raise PersonaRegistryError(
                f"未知程序角色: {role_id!r}；可用: {sorted(self.roles)}"
            ) from exc


def load_session_brief(path: Path | str) -> SessionBrief:
    target = Path(path)
    raw = yaml.safe_load(target.read_text(encoding="utf-8"))
    if raw is None:
        raise ValueError(f"会议简报为空: {target}")
    return SessionBrief.model_validate(raw)


def save_yaml(path: Path | str, data: Any) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=120),
        encoding="utf-8",
    )
    return target
