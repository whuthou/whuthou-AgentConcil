"""跨厅会议调度：按 Track 的 chamber 序列依次运行 MeetingRunner，并交接草案。"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import yaml

from .meeting_runner import AgentBackend, MeetingRunner
from .meeting_schema import (
    ChamberAssignment,
    ChamberRunSummary,
    MeetingScenario,
    MultiChamberScenario,
    MultiChamberState,
    UserDecision,
)
from .parliament_assembler import load_parliament
from .text import normalize_cn_text


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class MultiChamberError(ValueError):
    """跨厅流程错误。"""


class MultiChamberRunner:
    def __init__(
        self,
        scenario: MultiChamberScenario,
        parliament,
        backend: AgentBackend,
        out_dir: Path | str,
        max_steps_per_chamber: int = 80,
        tally_policy=None,
        renderer=None,
    ) -> None:
        self.scenario = scenario
        self.parliament = parliament
        self.backend = backend
        self.out_dir = Path(out_dir)
        self.max_steps_per_chamber = max_steps_per_chamber
        self.tally_policy = tally_policy
        self.renderer = renderer
        self.track = next((track for track in parliament.tracks if track.id == scenario.track_id), None)
        if self.track is None:
            raise MultiChamberError(f"未知轨道: {scenario.track_id}")
        self.assignments: dict[str, ChamberAssignment] = {
            item.chamber_id: item for item in scenario.chambers
        }
        for chamber_id in self.track.chambers:
            if chamber_id not in self.assignments:
                raise MultiChamberError(f"轨道 {self.track.id} 需要议事厅 {chamber_id} 的参与者，但场景未提供")
        self.state = MultiChamberState(
            session_id=scenario.session_id,
            track_id=self.track.id,
            topic=scenario.topic,
            draft_version=scenario.draft.version,
            draft_hash=scenario.draft.version_hash(),
            created_at=_now(),
            updated_at=_now(),
        )
        self.chamber_runners: list[MeetingRunner] = []

    def run(self) -> MultiChamberState:
        current_draft = self.scenario.draft
        background = self.scenario.background
        chamber_ids = self.track.chambers
        for index, chamber_id in enumerate(chamber_ids):
            chamber = self.parliament.chamber(chamber_id)
            if chamber is None:
                raise MultiChamberError(f"议会配置缺少议事厅: {chamber_id}")
            assignment = self.assignments[chamber_id]
            sub_scenario = MeetingScenario(
                session_id=f"{self.scenario.session_id}-{chamber_id}",
                parliament=self.scenario.parliament,
                chamber_id=chamber_id,
                track_id=self.track.id,
                topic=self.scenario.topic,
                background=background,
                agenda=self.scenario.agenda,
                draft=current_draft.model_copy(deep=True),
                participants=assignment.participants,
                script=[],
            )
            runner = MeetingRunner(
                sub_scenario,
                self.parliament,
                self.backend,
                out_dir=self.out_dir / chamber_id,
                max_steps=self.max_steps_per_chamber,
                tally_policy=self.tally_policy,
                renderer=self.renderer,
            )
            self.chamber_runners.append(runner)
            state = runner.run()
            result = state.result
            veto_votes = [vote for vote in state.votes if vote.vetoed]
            veto_holders = sorted({holder for vote in veto_votes for holder in vote.veto_holders})
            summary = ChamberRunSummary(
                chamber_id=chamber_id,
                phase=state.phase,
                outcome=result.outcome if result else state.phase,
                draft_version=state.draft.version,
                draft_hash=state.draft.version_hash(),
                yes=result.yes if result else 0,
                no=result.no if result else 0,
                abstain=result.abstain if result else 0,
                vetoed=bool(veto_votes),
                veto_holders=veto_holders,
                minutes_path=str(self.out_dir / chamber_id / "meeting" / "minutes.md"),
            )
            self.state.chamber_runs.append(summary)
            current_draft = state.draft
            self.state.draft_version = current_draft.version
            self.state.draft_hash = current_draft.version_hash()
            self.state.updated_at = _now()

            if state.phase == "failed":
                self.state.phase = "failed"
                self.state.outcome = "rejected"
                self._write()
                return self.state
            if result and result.outcome in {"rejected", "returned"}:
                has_next = index < len(chamber_ids) - 1
                if result.outcome == "rejected" and summary.vetoed and has_next:
                    # 否决后进入下一厅复审（例如 executive → assembly）
                    self.state.veto_review = True
                    self.state.veto_holders = veto_holders
                    background = (
                        background
                        + "\n\n【跨厅复审】上一议事厅对草案行使了否决（"
                        + "、".join(veto_holders)
                        + "）。本厅不是重新审议原案，而是对否决进行公开复审；"
                        "请说明你是维持否决、修改草案，还是支持继续。"
                    )
                    self._write()
                    continue
                self.state.phase = "completed"
                self.state.outcome = result.outcome
                self._write()
                return self.state
            # awaiting_user / adopted / pending_user 都视为本厅通过，进入下一厅
            if state.phase not in {"awaiting_user", "completed"}:
                raise MultiChamberError(f"议事厅 {chamber_id} 未达到可交接状态: {state.phase}")

        self.state.phase = "awaiting_user"
        self.state.outcome = "pending_user"
        self._write()
        return self.state

    def _write(self) -> None:
        self.out_dir.mkdir(parents=True, exist_ok=True)
        (self.out_dir / "multi_state.json").write_text(
            self.state.model_dump_json(indent=2),
            encoding="utf-8",
        )
        (self.out_dir / "minutes.md").write_text(render_multi_minutes(self.state), encoding="utf-8")
        calls = []
        for runner in self.chamber_runners:
            for call in runner.calls:
                row = dict(call)
                row["chamber"] = runner.engine.chamber.id
                calls.append(row)
        (self.out_dir / "agent_calls.jsonl").write_text(
            "\n".join(json.dumps(call, ensure_ascii=False) for call in calls) + "\n",
            encoding="utf-8",
        )


def render_multi_minutes(state: MultiChamberState) -> str:
    lines = [
        f"# {state.topic}",
        "",
        f"> 跨厅会议 `{state.session_id}` · track `{state.track_id}` · phase `{state.phase}`",
        "",
        "| 议事厅 | 结果 | 草案版本 | 票数 | 否决 | 纪要 |",
        "|---|---|---|---|---|---|",
    ]
    for run in state.chamber_runs:
        veto = "—"
        if run.vetoed:
            veto = "✓ " + "、".join(run.veto_holders)
        lines.append(
            f"| `{run.chamber_id}` | {run.outcome} | v{run.draft_version} | "
            f"赞成 {run.yes} / 反对 {run.no} / 弃权 {run.abstain} | {veto} | [纪要]({run.minutes_path}) |"
        )
    lines += [
        "",
        "## 最终状态",
        "",
        f"- 结果：**{state.outcome}**",
        f"- 最终草案：v{state.draft_version}（`{state.draft_hash}`）",
        f"- 阶段：`{state.phase}`",
    ]
    if state.veto_review:
        lines.append(f"- 否决复审：是（否决者：{'、'.join(state.veto_holders)}）")
    if state.user_decision:
        lines += [
            "",
            "## 用户决定",
            "",
            f"- 决定：**{state.user_decision.decision}**",
            f"- 理由：{state.user_decision.reason or '（未提供）'}",
        ]
    return normalize_cn_text("\n".join(lines).strip() + "\n")


def apply_multi_user_decision(state: MultiChamberState, decision: str, reason: str = "") -> MultiChamberState:
    if state.phase != "awaiting_user":
        raise MultiChamberError(f"当前 phase={state.phase}，不在等待用户批准")
    if decision not in {"approve", "reject", "return"}:
        raise MultiChamberError("decision 必须是 approve/reject/return")
    state.user_decision = UserDecision(decision=decision, reason=reason.strip(), at=_now())
    state.outcome = {"approve": "adopted", "reject": "rejected", "return": "returned"}[decision]
    state.phase = "completed"
    state.updated_at = _now()
    return state


def load_multi_scenario(path: Path | str) -> MultiChamberScenario:
    target = Path(path)
    if not target.exists():
        try:
            from .plugin_registry import default_registry

            target = default_registry().scenario_path(target.stem)
        except Exception:
            pass
    raw = yaml.safe_load(target.read_text(encoding="utf-8"))
    if raw is None:
        raise MultiChamberError(f"跨厅场景为空: {path}")
    return MultiChamberScenario.model_validate(raw)


def load_multi_state(path: Path | str) -> MultiChamberState:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if raw is None:
        raise MultiChamberError(f"跨厅状态为空: {path}")
    return MultiChamberState.model_validate(raw)


def save_multi_state(path: Path | str, state: MultiChamberState) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(state.model_dump_json(indent=2), encoding="utf-8")
    return target


def run_multi(
    scenario_path: Path | str,
    out_dir: Path | str,
    backend: AgentBackend,
    max_steps_per_chamber: int = 80,
) -> MultiChamberState:
    scenario_path = Path(scenario_path)
    scenario = load_multi_scenario(scenario_path)
    parliament_path = Path(scenario.parliament)
    for candidate in (parliament_path, scenario_path.parent / scenario.parliament, scenario_path.parent.parent / scenario.parliament):
        if candidate.exists():
            parliament_path = candidate
            break
    parliament = load_parliament(parliament_path)
    runner = MultiChamberRunner(scenario, parliament, backend, Path(out_dir), max_steps_per_chamber)
    return runner.run()
