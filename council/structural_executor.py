"""模式二：把 StructuralResolution 应用到 ParliamentConfig。

安全约束：
- 只接受白名单 target / operation；
- 不能关闭用户最终批准权；
- 必须 user_approved=True 才应用；
- 应用前 validate_parliament，应用后返回 diff；
- 保留 previous_config 供回滚。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from .parliament_assembler import diff_parliaments, validate_parliament
from .parliament_modules import STAGE_MODULES
from .parliament_schema import (
    ChamberConfig,
    ParliamentConfig,
    RoleConfig,
    SeatConfig,
    StageConfig,
    TrackConfig,
    VotingConfig,
)
from .structural_schema import StructuralChange, StructuralResolution


class StructuralResolutionError(ValueError):
    """结构决议非法。"""


class StructuralApprovalRequired(StructuralResolutionError):
    """结构变更尚未获得用户批准。"""


@dataclass
class StructuralApplyResult:
    resolution: StructuralResolution
    previous_config: ParliamentConfig
    new_config: ParliamentConfig
    diff: object
    warnings: list[str]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _bump_version(version: str) -> str:
    parts = version.split(".")
    if parts and parts[-1].isdigit():
        parts[-1] = str(int(parts[-1]) + 1)
        return ".".join(parts)
    return version + ".1"


def _chamber_for_target(config: ParliamentConfig, target: str) -> tuple[ChamberConfig, str]:
    parts = target.split(".")
    if parts[0] != "chamber":
        raise StructuralResolutionError(f"不是 chamber target: {target}")
    if len(parts) == 2:
        if len(config.chambers) != 1:
            raise StructuralResolutionError(
                f"{target} 未指定议事厅 id，但议会有 {len(config.chambers)} 个议事厅，请写成 chamber.<id>.<field>"
            )
        return config.chambers[0], parts[1]
    if len(parts) == 3:
        chamber = config.chamber(parts[1])
        if chamber is None:
            raise StructuralResolutionError(f"未知议事厅: {parts[1]}")
        return chamber, parts[2]
    raise StructuralResolutionError(f"无法解析 target: {target}")


def _role_id(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict) and value.get("id"):
        return str(value["id"])
    raise StructuralResolutionError("role 变更需要角色 id 或包含 id 的对象")


def _apply_change(config: ParliamentConfig, change: StructuralChange) -> None:
    target = change.target
    op = change.operation

    if target == "userAuthority.finalApproval":
        if op != "assert":
            raise StructuralResolutionError("userAuthority.finalApproval 只允许 assert")
        if change.value is not True:
            raise StructuralResolutionError("不得关闭用户最终批准权")
        config.user_authority.final_approval = True
        return

    if target in {"userAuthority.can_veto", "userAuthority.can_return", "userAuthority.binding_default"}:
        if op != "assert" or change.value is not True:
            raise StructuralResolutionError(f"{target} 只能 assert true，不能放宽用户权力")
        attr = target.split(".")[1]
        setattr(config.user_authority, attr, True)
        return

    if target.startswith("track."):
        parts = target.split(".")
        if len(parts) != 3:
            raise StructuralResolutionError(f"无法解析 track target: {target}")
        track = next((item for item in config.tracks if item.id == parts[1]), None)
        if track is None:
            raise StructuralResolutionError(f"未知轨道: {parts[1]}")
        field = parts[2]
        if field == "agenda_types":
            if op not in {"add", "remove"} or not isinstance(change.value, str):
                raise StructuralResolutionError("track.agenda_types 只支持 add/remove 字符串")
            if op == "add":
                if change.value not in track.agenda_types:
                    track.agenda_types.append(change.value)
            else:
                if change.value not in track.agenda_types:
                    raise StructuralResolutionError(f"轨道没有议程类型: {change.value}")
                track.agenda_types.remove(change.value)
            return
        if field == "chambers":
            if op != "set" or not isinstance(change.value, list):
                raise StructuralResolutionError("track.chambers 只支持 set 列表")
            for chamber_id in change.value:
                if config.chamber(str(chamber_id)) is None:
                    raise StructuralResolutionError(f"未知议事厅: {chamber_id}")
            track.chambers = [str(item) for item in change.value]
            return
        raise StructuralResolutionError(f"未知 track 字段: {field}")

    if target.startswith("chamber"):
        chamber, field = _chamber_for_target(config, target)
        if field == "roles":
            if op == "add":
                role = RoleConfig.model_validate(change.value)
                if any(item.id == role.id for item in chamber.roles):
                    raise StructuralResolutionError(f"角色已存在: {role.id}")
                chamber.roles.append(role)
                return
            if op == "remove":
                role_id = _role_id(change.value)
                if not any(item.id == role_id for item in chamber.roles):
                    raise StructuralResolutionError(f"角色不存在: {role_id}")
                chamber.roles = [item for item in chamber.roles if item.id != role_id]
                return
            if op == "replace":
                role = RoleConfig.model_validate(change.value)
                index = next((i for i, item in enumerate(chamber.roles) if item.id == role.id), None)
                if index is None:
                    raise StructuralResolutionError(f"角色不存在: {role.id}")
                chamber.roles[index] = role
                return
            raise StructuralResolutionError("chamber.roles 只支持 add/remove/replace")
        if field == "seats":
            if op != "set":
                raise StructuralResolutionError("chamber.seats 只支持 set")
            chamber.seats = SeatConfig.model_validate(change.value)
            return
        if field == "voting":
            if op != "set":
                raise StructuralResolutionError("chamber.voting 只支持 set")
            chamber.voting = VotingConfig.model_validate(change.value)
            return
        if field == "stages":
            if op == "set":
                if not isinstance(change.value, list):
                    raise StructuralResolutionError("chamber.stages set 需要阶段 id 列表")
                stages: list[StageConfig] = []
                for stage_id in change.value:
                    if stage_id not in STAGE_MODULES:
                        raise StructuralResolutionError(f"未知阶段: {stage_id}")
                    stages.append(STAGE_MODULES[stage_id].model_copy(deep=True))
                chamber.stages = stages
                return
            if op == "add":
                if change.value not in STAGE_MODULES:
                    raise StructuralResolutionError(f"未知阶段: {change.value}")
                if any(item.id == change.value for item in chamber.stages):
                    raise StructuralResolutionError(f"阶段已存在: {change.value}")
                chamber.stages.append(STAGE_MODULES[change.value].model_copy(deep=True))
                return
            if op == "remove":
                if not any(item.id == change.value for item in chamber.stages):
                    raise StructuralResolutionError(f"阶段不存在: {change.value}")
                chamber.stages = [item for item in chamber.stages if item.id != change.value]
                return
            raise StructuralResolutionError("chamber.stages 只支持 set/add/remove")
        raise StructuralResolutionError(f"未知 chamber 字段: {field}")

    raise StructuralResolutionError(f"不允许的 target: {target}")


class ResolutionExecutor:
    def validate(self, resolution: StructuralResolution, parliament: ParliamentConfig) -> list[str]:
        problems: list[str] = []
        if not resolution.requires_user_approval:
            problems.append("结构决议必须 requires_user_approval=true")
        try:
            config = parliament.model_copy(deep=True)
            for change in resolution.changes:
                _apply_change(config, change)
            report = validate_parliament(config)
            problems.extend(f"{issue.level}:{issue.message}" for issue in report.errors)
        except StructuralResolutionError as exc:
            problems.append(str(exc))
        except Exception as exc:
            problems.append(f"应用校验失败: {exc}")
        return problems

    def apply(
        self,
        resolution: StructuralResolution,
        parliament: ParliamentConfig,
        user_approved: bool = False,
    ) -> StructuralApplyResult:
        if resolution.requires_user_approval and not user_approved:
            raise StructuralApprovalRequired("结构变更需要用户批准；请先展示 diff 并取得 user_approved")
        problems = self.validate(resolution, parliament)
        if problems:
            raise StructuralResolutionError("结构决议校验失败:\n- " + "\n- ".join(problems))

        new_config = parliament.model_copy(deep=True)
        for change in resolution.changes:
            _apply_change(new_config, change)

        new_config.version = _bump_version(parliament.version)
        new_config.provenance.source = "parliament_resolution"
        new_config.provenance.request_id = resolution.resolution_id
        new_config.provenance.resolution_id = resolution.resolution_id
        new_config.provenance.authorized_by = "user"
        new_config.provenance.based_on_version = parliament.version
        new_config.provenance.user_approved = True
        new_config.provenance.created_at = _now()
        new_config.provenance.notes = (
            (new_config.provenance.notes + "\n" if new_config.provenance.notes else "")
            + f"由结构决议 {resolution.resolution_id} 生成：{resolution.title}"
        )
        report = validate_parliament(new_config)
        diff = diff_parliaments(parliament, new_config)
        return StructuralApplyResult(
            resolution=resolution,
            previous_config=parliament,
            new_config=new_config,
            diff=diff,
            warnings=[f"{issue.level}:{issue.message}" for issue in report.warnings],
        )
