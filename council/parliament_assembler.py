"""Lead 的议会组装器：按请求选择模块、覆盖参数、校验并输出可审计配置。"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from .parliament_modules import (
    CHAMBER_MODULES,
    DEFAULT_USER_AUTHORITY,
    MOTION_MODULES,
    PRESETS,
    ROLE_MODULES,
    SEAT_MODULES,
    STAGE_MODULES,
    TRACK_MODULES,
)
from .parliament_schema import (
    ChamberConfig,
    ChamberRequest,
    ParliamentChange,
    ParliamentConfig,
    ParliamentDiff,
    ParliamentRequest,
    Provenance,
    RoleConfig,
    TrackConfig,
    TrackRequest,
    UserAuthorityConfig,
)
from .registry import deep_merge
from .schema import ValidationReport


class ParliamentAssemblyError(ValueError):
    """议会组装失败。"""


def _expand_seats(value: Any) -> Any:
    if isinstance(value, str):
        if value not in SEAT_MODULES:
            raise ParliamentAssemblyError(f"未知席位模块: {value}")
        return SEAT_MODULES[value].model_dump()
    return value


def _expand_roles(value: Any) -> Any:
    if not isinstance(value, list):
        return value
    expanded: list[Any] = []
    for item in value:
        if isinstance(item, str):
            if item not in ROLE_MODULES:
                raise ParliamentAssemblyError(f"未知角色模块: {item}")
            expanded.append(ROLE_MODULES[item].model_dump())
        else:
            expanded.append(item)
    return expanded


def _expand_by_module(value: Any, modules: dict[str, Any], label: str) -> Any:
    if not isinstance(value, list):
        return value
    expanded: list[Any] = []
    for item in value:
        if isinstance(item, str):
            if item not in modules:
                raise ParliamentAssemblyError(f"未知{label}模块: {item}")
            expanded.append(modules[item].model_dump())
        else:
            expanded.append(item)
    return expanded


def _normalize_chamber_overrides(overrides: dict[str, Any]) -> dict[str, Any]:
    data = dict(overrides)
    if "seats" in data:
        data["seats"] = _expand_seats(data["seats"])
    if "roles" in data:
        data["roles"] = _expand_roles(data["roles"])
    if "motions" in data:
        data["motions"] = _expand_by_module(data["motions"], MOTION_MODULES, "动议")
    if "stages" in data:
        data["stages"] = _expand_by_module(data["stages"], STAGE_MODULES, "阶段")
    return data


def build_chamber(module: str, request: ChamberRequest) -> ChamberConfig:
    if module not in CHAMBER_MODULES:
        raise ParliamentAssemblyError(f"未知议事厅模块: {module}；可用: {sorted(CHAMBER_MODULES)}")
    base = CHAMBER_MODULES[module].model_dump()
    data = deep_merge(base, _normalize_chamber_overrides(request.overrides))
    if request.id:
        data["id"] = request.id
    if request.name:
        data["name"] = request.name
    try:
        return ChamberConfig.model_validate(data)
    except Exception as exc:
        raise ParliamentAssemblyError(f"议事厅 {module} 组装失败: {exc}") from exc


def build_track(module: str, request: TrackRequest) -> TrackConfig:
    if module not in TRACK_MODULES:
        raise ParliamentAssemblyError(f"未知轨道模块: {module}；可用: {sorted(TRACK_MODULES)}")
    base = TRACK_MODULES[module].model_dump()
    data = deep_merge(base, request.overrides)
    if request.id:
        data["id"] = request.id
    if request.label:
        data["label"] = request.label
    try:
        return TrackConfig.model_validate(data)
    except Exception as exc:
        raise ParliamentAssemblyError(f"轨道 {module} 组装失败: {exc}") from exc


def assemble(request: ParliamentRequest) -> tuple[ParliamentConfig | None, ValidationReport]:
    """按请求组装议会；返回 (config, report)。结构性错误时 config 为 None。"""
    report = ValidationReport()
    if request.preset not in PRESETS:
        report.add("error", "unknown-preset", f"未知预置: {request.preset}；可用: {sorted(PRESETS)}")
        return None, report

    preset = PRESETS[request.preset]
    try:
        if request.chambers:
            chambers = [build_chamber(item.module, item) for item in request.chambers]
        else:
            chambers = [build_chamber(module, ChamberRequest(module=module)) for module in preset["chambers"]]
        if request.tracks:
            tracks = [build_track(item.module, item) for item in request.tracks]
        else:
            tracks = [build_track(module, TrackRequest(module=module)) for module in preset["tracks"]]
    except ParliamentAssemblyError as exc:
        report.add("error", "assembly-failed", str(exc))
        return None, report

    user_authority_data = DEFAULT_USER_AUTHORITY.model_dump()
    user_authority_data = deep_merge(user_authority_data, request.user_authority)
    try:
        user_authority = UserAuthorityConfig.model_validate(user_authority_data)
    except Exception as exc:
        report.add("error", "bad-user-authority", f"user_authority 校验失败: {exc}")
        return None, report

    provenance_data = dict(request.provenance)
    provenance_data.setdefault("source", "user_request")
    provenance_data.setdefault("request_id", request.id)
    provenance_data.setdefault("created_at", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    try:
        provenance = Provenance.model_validate(provenance_data)
    except Exception as exc:
        report.add("error", "bad-provenance", f"provenance 校验失败: {exc}")
        return None, report

    config = ParliamentConfig(
        id=request.id,
        name=request.name or str(preset.get("name", request.preset)),
        version=request.version,
        description=request.description or str(preset.get("description", "")),
        chambers=chambers,
        tracks=tracks,
        user_authority=user_authority,
        provenance=provenance,
    )
    validation = validate_parliament(config)
    report.issues.extend(validation.issues)
    return config, report


def validate_parliament(config: ParliamentConfig) -> ValidationReport:
    report = ValidationReport()
    if not config.chambers:
        report.add("error", "no-chambers", "议会没有议事厅")
        return report
    if not config.tracks:
        report.add("error", "no-tracks", "议会没有议程轨道")

    chamber_ids: set[str] = set()
    for chamber in config.chambers:
        if chamber.id in chamber_ids:
            report.add("error", "duplicate-chamber", f"重复的议事厅 id: {chamber.id}", chamber.id)
        chamber_ids.add(chamber.id)

        seats = chamber.seats
        if seats.mode == "all_members" and seats.total is not None:
            report.add("warning", "all-members-total", f"{chamber.id}: all_members 模式通常不应指定 total", chamber.id)
        if seats.mode != "all_members" and seats.total is None:
            report.add("error", "missing-total", f"{chamber.id}: {seats.mode} 模式必须指定 seats.total", chamber.id)
        if seats.total is not None and seats.permanent + seats.elected > seats.total:
            report.add(
                "error",
                "seat-overflow",
                f"{chamber.id}: permanent + elected = {seats.permanent + seats.elected} 超过 total={seats.total}",
                chamber.id,
            )

        if not chamber.roles:
            report.add("error", "no-roles", f"{chamber.id}: 没有角色", chamber.id)
        voting_roles = chamber.voting_roles()
        if not voting_roles:
            report.add("error", "no-voting-roles", f"{chamber.id}: 没有有表决权的角色", chamber.id)
        role_ids = {role.id for role in chamber.roles}
        if len(role_ids) != len(chamber.roles):
            report.add("warning", "duplicate-role", f"{chamber.id}: 存在重复角色 id", chamber.id)

        if not chamber.stages:
            report.add("error", "no-stages", f"{chamber.id}: 没有阶段", chamber.id)
        stage_ids = {stage.id for stage in chamber.stages}
        if len(stage_ids) != len(chamber.stages):
            report.add("warning", "duplicate-stage", f"{chamber.id}: 存在重复阶段 id", chamber.id)
        motion_ids = {motion.id for motion in chamber.motions}
        for stage in chamber.stages:
            unknown = set(stage.allowed_motions) - motion_ids
            if unknown:
                report.add(
                    "warning",
                    "stage-motion-unknown",
                    f"{chamber.id}/{stage.id}: 引用了未注册的动议 {sorted(unknown)}",
                    chamber.id,
                )

        for label, rule in (("procedural", chamber.voting.procedural), ("substantive", chamber.voting.substantive)):
            if rule.threshold == "custom" and rule.value is None:
                report.add("error", "custom-threshold", f"{chamber.id}/{label}: custom 阈值缺少 value", chamber.id)
            if rule.veto and rule.veto.enabled:
                if not rule.veto.holders:
                    report.add("error", "veto-no-holders", f"{chamber.id}/{label}: 启用否决但没有 holders", chamber.id)
                missing = set(rule.veto.holders) - role_ids
                if missing:
                    report.add(
                        "warning",
                        "veto-holder-unknown",
                        f"{chamber.id}/{label}: 否决 holders 不在角色表中 {sorted(missing)}",
                        chamber.id,
                    )
        if chamber.voting.procedural.veto and chamber.voting.procedural.veto.enabled:
            report.add("warning", "procedural-veto", f"{chamber.id}: 程序表决通常不应启用否决", chamber.id)

        if chamber.kind == "constitutional":
            if chamber.voting.substantive.threshold != "two_thirds":
                report.add("warning", "constitutional-threshold", f"{chamber.id}: 宪制会议建议使用 2/3 门槛", chamber.id)
            if chamber.voting.substantive.denominator != "all_seats":
                report.add("warning", "constitutional-denominator", f"{chamber.id}: 宪制会议建议使用全体席位分母", chamber.id)

    track_ids: set[str] = set()
    covered: set[str] = set()
    for track in config.tracks:
        if track.id in track_ids:
            report.add("error", "duplicate-track", f"重复的轨道 id: {track.id}", track.id)
        track_ids.add(track.id)
        for agenda_type in track.agenda_types:
            if agenda_type in covered:
                report.add("warning", "agenda-covered-twice", f"议程类型 {agenda_type} 被多个轨道覆盖", track.id)
            covered.add(agenda_type)
        for chamber_id in track.chambers:
            if chamber_id not in chamber_ids:
                report.add("error", "track-chamber-missing", f"{track.id}: 引用不存在的议事厅 {chamber_id}", track.id)
        if "meta" in track.agenda_types and not track.user_approval:
            report.add("error", "meta-no-user-approval", f"{track.id}: 元议程必须要求用户批准", track.id)
        if "meta" in track.agenda_types:
            has_constitutional = any(
                config.chamber(chamber_id) and config.chamber(chamber_id).kind == "constitutional"
                for chamber_id in track.chambers
            )
            if not has_constitutional:
                report.add("warning", "meta-no-constitutional", f"{track.id}: 元议程轨道没有宪制会议", track.id)

    for required in ("open", "decision"):
        if required not in covered:
            report.add("warning", "agenda-uncovered", f"没有轨道覆盖 {required} 议程", required)
    if config.tracks:
        if config.chamber("constitutional") and not config.user_authority.final_approval:
            report.add("warning", "constitutional-no-final-approval", "存在宪制会议，但用户 final_approval=false")
    if config.provenance.source == "parliament_resolution":
        if not config.provenance.user_approved:
            report.add(
                "warning",
                "structural-change-not-approved",
                "议会决议导致的结构变化尚未获得用户批准",
            )
        if not config.provenance.resolution_id:
            report.add("warning", "missing-resolution-id", "parliament_resolution 来源缺少 resolution_id")
        if not config.provenance.based_on_version:
            report.add("warning", "missing-base-version", "结构变化缺少 based_on_version，无法审计差异")
    return report


def _diff_value(before: Any, after: Any, path: str, changes: list[ParliamentChange]) -> None:
    if isinstance(before, dict) and isinstance(after, dict):
        for key in sorted(set(before) | set(after)):
            child = f"{path}.{key}" if path else key
            if key not in before:
                changes.append(ParliamentChange(path=child, kind="added", after=after[key]))
            elif key not in after:
                changes.append(ParliamentChange(path=child, kind="removed", before=before[key]))
            else:
                _diff_value(before[key], after[key], child, changes)
        return
    if isinstance(before, list) and isinstance(after, list):
        before_ids = [item.get("id") for item in before if isinstance(item, dict) and item.get("id")]
        after_ids = [item.get("id") for item in after if isinstance(item, dict) and item.get("id")]
        if before_ids and after_ids and len(before_ids) == len(before) and len(after_ids) == len(after):
            before_map = {item["id"]: item for item in before}
            after_map = {item["id"]: item for item in after}
            for key in sorted(set(before_map) | set(after_map)):
                child = f"{path}[{key}]"
                if key not in before_map:
                    changes.append(ParliamentChange(path=child, kind="added", after=after_map[key]))
                elif key not in after_map:
                    changes.append(ParliamentChange(path=child, kind="removed", before=before_map[key]))
                else:
                    _diff_value(before_map[key], after_map[key], child, changes)
            return
    if before != after:
        changes.append(ParliamentChange(path=path or "$", kind="changed", before=before, after=after))


def diff_parliaments(before: ParliamentConfig, after: ParliamentConfig) -> ParliamentDiff:
    changes: list[ParliamentChange] = []
    _diff_value(before.model_dump(), after.model_dump(), "", changes)
    added = sum(1 for change in changes if change.kind == "added")
    removed = sum(1 for change in changes if change.kind == "removed")
    changed = sum(1 for change in changes if change.kind == "changed")
    return ParliamentDiff(
        changes=changes,
        summary=f"{added} added, {removed} removed, {changed} changed",
    )


def load_parliament(path: Path | str) -> ParliamentConfig:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if raw is None:
        raise ValueError(f"议会配置为空: {path}")
    return ParliamentConfig.model_validate(raw)


def load_request(path: Path | str) -> ParliamentRequest:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if raw is None:
        raise ValueError(f"组装请求为空: {path}")
    return ParliamentRequest.model_validate(raw)


def save_parliament(path: Path | str, config: ParliamentConfig) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        yaml.safe_dump(config.model_dump(), allow_unicode=True, sort_keys=False, width=120),
        encoding="utf-8",
    )
    return target
