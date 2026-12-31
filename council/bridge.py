"""Council Python sidecar for the DSH Host plugin (Phase 3).

所有命令都是一次性进程：
  python -m council.bridge create ...
  python -m council.bridge start --run ...
  python -m council.bridge status --run ...
  python -m council.bridge decide --run ... --decision approve
  python -m council.bridge minutes --run ...
  python -m council.bridge list --runs ...
输出到 stdout 的是 JSON；日志走 stderr。
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import yaml

from .advisory import AdvisoryCouncil
from .advisory_schema import AdvisoryRequest
from .brief_builder import apply_brief, brief_draft_source
from .brief_schema import MeetingBrief
from .meeting_engine import apply_user_decision
from .meeting_minutes import write_run
from .meeting_runner import MeetingRunner
from .meeting_schema import MeetingScenario, MeetingState, MultiChamberScenario
from .multi_chamber_runner import (
    MultiChamberRunner,
    apply_multi_user_decision,
    load_multi_scenario,
    load_multi_state,
    render_multi_minutes,
    save_multi_state,
)
from .parliament_assembler import load_parliament, save_parliament
from .parliament_render import render_diff_md
from .plugin_registry import PluginRegistry, default_registry
from .plugin_runtime import activate_plugins
from .structural_executor import ResolutionExecutor, StructuralResolutionError
from .structural_extractor import StructuralExtractionError, extract_structural_resolution
from .structural_schema import StructuralResolution


@dataclass
class RunManifest:
    run_id: str
    kind: str
    scenario: str
    parliament: str
    out: str
    backend: str = "scripted"
    model: str = "deepseek-chat"
    tally_policy: str = "default"
    renderer: str = "markdown"
    max_steps: int = 80
    created_at: str = ""
    topic: str = ""
    draft_source: str = "template"
    brief: dict | None = None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _json(data) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def _resolve_scenario(value: str) -> Path:
    path = Path(value)
    if path.exists():
        return path
    return default_registry().scenario_path(path.stem)


def _resolve_parliament(scenario_path: Path, value: str) -> Path:
    target = Path(value)
    candidates = [
        target,
        scenario_path.parent / target,
        scenario_path.parent.parent / target,
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    try:
        return default_registry().parliament_path(target.stem)
    except Exception as exc:
        raise FileNotFoundError(f"找不到议会配置: {value}") from exc


def _read_yaml(path: Path) -> dict:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if raw is None:
        raise ValueError(f"场景为空: {path}")
    return raw


def _is_multi(raw: dict) -> bool:
    return "chambers" in raw and "chamber_id" not in raw


def cmd_create(args: argparse.Namespace) -> int:
    scenario_path = _resolve_scenario(args.scenario)
    raw = _read_yaml(scenario_path)
    multi = _is_multi(raw)
    scenario = MultiChamberScenario.model_validate(raw) if multi else MeetingScenario.model_validate(raw)
    parliament_path = _resolve_parliament(scenario_path, scenario.parliament)
    load_parliament(parliament_path)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    brief = MeetingBrief.model_validate_json(args.brief_json) if args.brief_json else None
    if brief is not None:
        scenario = apply_brief(scenario, brief)
        generated = out / "scenario.yaml"
        generated.write_text(
            yaml.safe_dump(scenario.model_dump(mode="json"), allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
        scenario_path = generated
        draft_source = brief_draft_source(brief)
        topic = brief.topic
    else:
        draft_source = "template"
        topic = scenario.topic
    manifest = RunManifest(
        run_id=args.run_id or out.name,
        kind="multi" if multi else "single",
        scenario=str(scenario_path.resolve()),
        parliament=str(parliament_path.resolve()),
        out=str(out.resolve()),
        backend=args.backend,
        model=args.model,
        tally_policy=args.tally_policy,
        renderer=args.renderer,
        max_steps=args.max_steps,
        created_at=_now(),
        topic=topic,
        draft_source=draft_source,
        brief=brief.model_dump(mode="json") if brief else None,
    )
    (out / "run.json").write_text(
        json.dumps(asdict(manifest), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    _json({
        "runId": manifest.run_id,
        "kind": manifest.kind,
        "out": manifest.out,
        "phase": "created",
        "topic": manifest.topic,
        "draftSource": manifest.draft_source,
    })
    return 0


def cmd_start(args: argparse.Namespace) -> int:
    run_dir = Path(args.run)
    manifest = RunManifest(**json.loads((run_dir / "run.json").read_text(encoding="utf-8")))
    parliament = load_parliament(manifest.parliament)
    runtime = activate_plugins()
    runtime.require_ok()
    backend = runtime.create_backend(manifest.backend, model=manifest.model)
    policy = runtime.get_policy(manifest.tally_policy)
    renderer = runtime.get_renderer(manifest.renderer)
    if manifest.kind == "multi":
        scenario = load_multi_scenario(manifest.scenario)
        runner = MultiChamberRunner(
            scenario,
            parliament,
            backend,
            out_dir=run_dir,
            max_steps_per_chamber=manifest.max_steps,
            tally_policy=policy,
            renderer=renderer,
        )
    else:
        scenario = MeetingScenario.model_validate(_read_yaml(Path(manifest.scenario)))
        runner = MeetingRunner(
            scenario,
            parliament,
            backend,
            out_dir=run_dir,
            max_steps=manifest.max_steps,
            tally_policy=policy,
            renderer=renderer,
        )
    state = runner.run()
    if manifest.kind == "multi":
        summary = {
            "runId": manifest.run_id,
            "kind": "multi",
            "phase": state.phase,
            "outcome": state.outcome,
            "draftVersion": state.draft_version,
            "chambers": [run.model_dump() for run in state.chamber_runs],
        }
    else:
        summary = {
            "runId": manifest.run_id,
            "kind": "single",
            "phase": state.phase,
            "stage": state.stage_id,
            "outcome": state.result.outcome if state.result else None,
            "yes": state.result.yes if state.result else 0,
            "no": state.result.no if state.result else 0,
            "draftVersion": state.draft.version,
        }
    _json(summary)
    return 0


def _status(run_dir: Path) -> dict:
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    if manifest.get("kind") == "multi":
        state_path = run_dir / "multi_state.json"
        if not state_path.exists():
            return {"runId": manifest["run_id"], "kind": "multi", "phase": "created", "topic": manifest.get("topic", "")}
        state = load_multi_state(state_path)
        return {
            "runId": manifest["run_id"],
            "kind": "multi",
            "phase": state.phase,
            "topic": manifest.get("topic", ""),
            "outcome": state.outcome,
            "draftVersion": state.draft_version,
            "vetoReview": state.veto_review,
            "chambers": [run.model_dump() for run in state.chamber_runs],
        }
    state_path = run_dir / "meeting" / "state.json"
    if not state_path.exists():
        return {"runId": manifest["run_id"], "kind": "single", "phase": "created", "topic": manifest.get("topic", "")}
    state = json.loads(state_path.read_text(encoding="utf-8"))
    result = state.get("result") or {}
    return {
        "runId": manifest["run_id"],
        "kind": "single",
        "phase": state.get("phase"),
        "topic": state.get("topic") or manifest.get("topic", ""),
        "stage": state.get("stage_id"),
        "outcome": result.get("outcome"),
        "yes": result.get("yes", 0),
        "no": result.get("no", 0),
        "abstain": result.get("abstain", 0),
        "draftVersion": (state.get("draft") or {}).get("version"),
    }


def cmd_status(args: argparse.Namespace) -> int:
    _json(_status(Path(args.run)))
    return 0


def cmd_inspect(args: argparse.Namespace) -> int:
    """给 UI 返回比 status 更完整的状态：事件、草案、票、修正案。"""
    run_dir = Path(args.run)
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    if manifest.get("kind") == "multi":
        state = load_multi_state(run_dir / "multi_state.json") if (run_dir / "multi_state.json").exists() else None
        _json({
            "manifest": manifest,
            "status": _status(run_dir),
            "multiState": state.model_dump() if state else None,
        })
        return 0
    state_path = run_dir / "meeting" / "state.json"
    if not state_path.exists():
        _json({"manifest": manifest, "status": _status(run_dir)})
        return 0
    state = json.loads(state_path.read_text(encoding="utf-8"))
    _json({
        "manifest": manifest,
        "status": _status(run_dir),
        "state": state,
        "events": state.get("events", [])[-80:],
    })
    return 0


def cmd_decide(args: argparse.Namespace) -> int:
    run_dir = Path(args.run)
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    if manifest.get("kind") == "multi":
        state_path = run_dir / "multi_state.json"
        state = load_multi_state(state_path)
        state = apply_multi_user_decision(state, args.decision, args.reason)
        save_multi_state(state_path, state)
        (run_dir / "minutes.md").write_text(render_multi_minutes(state), encoding="utf-8")
        _json({"runId": state.session_id, "phase": state.phase, "outcome": state.outcome})
        return 0
    state_path = run_dir / "meeting" / "state.json"
    from .meeting_schema import MeetingState

    state = MeetingState.model_validate(json.loads(state_path.read_text(encoding="utf-8")))
    state = apply_user_decision(state, args.decision, args.reason)
    write_run(run_dir / "meeting", state)
    _json({"runId": state.session_id, "phase": state.phase, "outcome": state.result.outcome if state.result else None})
    return 0


def cmd_minutes(args: argparse.Namespace) -> int:
    run_dir = Path(args.run)
    multi_minutes = run_dir / "minutes.md"
    single_minutes = run_dir / "meeting" / "minutes.md"
    path = multi_minutes if multi_minutes.exists() else single_minutes
    if not path.exists():
        raise FileNotFoundError(f"纪要尚不存在: {path}")
    print(path.read_text(encoding="utf-8"))
    return 0


def cmd_advise(args: argparse.Namespace) -> int:
    if args.request_file:
        raw = Path(args.request_file).read_text(encoding="utf-8")
    else:
        raw = args.request_json
    if not raw:
        raise ValueError("需要 --request-json 或 --request-file")
    request = AdvisoryRequest.model_validate_json(raw)
    runtime = activate_plugins()
    runtime.require_ok()
    backend = runtime.create_backend("deepseek", model=args.model, max_tokens=3000)
    result = AdvisoryCouncil(backend).run(request)
    payload = result.model_dump(mode="json")
    if args.out:
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _json(payload)
    return 0


def _load_single_run(run_dir: Path):
    manifest = RunManifest(**json.loads((run_dir / "run.json").read_text(encoding="utf-8")))
    if manifest.kind != "single":
        raise ValueError("结构决议抽取/应用目前只支持 single-chamber run")
    parliament = load_parliament(manifest.parliament)
    state_path = run_dir / "meeting" / "state.json"
    if not state_path.exists():
        raise FileNotFoundError(f"会议状态不存在: {state_path}")
    state = MeetingState.model_validate(json.loads(state_path.read_text(encoding="utf-8")))
    return manifest, parliament, state


def cmd_structural_extract(args: argparse.Namespace) -> int:
    run_dir = Path(args.run)
    manifest, parliament, state = _load_single_run(run_dir)
    runtime = activate_plugins()
    runtime.require_ok()
    backend = runtime.create_backend("deepseek", model=args.model, max_tokens=3000)
    resolution = extract_structural_resolution(state, parliament, backend)
    preview = ResolutionExecutor().apply(resolution, parliament, user_approved=True)
    resolution_path = run_dir / "structural_resolution.yaml"
    resolution_path.write_text(
        yaml.safe_dump(resolution.model_dump(mode="json"), allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    diff_path = run_dir / "structural_diff.md"
    diff_path.write_text(render_diff_md(preview.diff), encoding="utf-8")
    _json({
        "runId": manifest.run_id,
        "resolution": resolution.model_dump(mode="json"),
        "diff": preview.diff.model_dump(mode="json"),
        "diffMarkdown": render_diff_md(preview.diff),
        "resolutionFile": str(resolution_path),
        "requiresUserApproval": True,
        "configPath": None,
        "nextVersion": preview.new_config.version,
    })
    return 0


def cmd_structural_apply(args: argparse.Namespace) -> int:
    run_dir = Path(args.run)
    if not args.user_approved:
        raise ValueError("结构决议应用需要 --user-approved")
    manifest, parliament, state = _load_single_run(run_dir)
    if not state.agenda or state.agenda[0].kind != "meta":
        raise ValueError("只有 meta 议程的会议才能应用结构决议")
    if state.phase != "completed" or not state.result or state.result.outcome != "adopted":
        raise ValueError("会议尚未完成或草案未通过，不能应用结构决议")
    resolution_path = Path(args.resolution_file) if args.resolution_file else run_dir / "structural_resolution.yaml"
    resolution = StructuralResolution.model_validate(yaml.safe_load(resolution_path.read_text(encoding="utf-8")))
    result = ResolutionExecutor().apply(resolution, parliament, user_approved=True)
    if args.out:
        out_path = Path(args.out)
    else:
        stem = Path(manifest.parliament).stem
        base = Path(manifest.parliament).with_name(f"{stem}_v{result.new_config.version}.yaml")
        out_path = base
        suffix = 2
        while out_path.exists():
            out_path = base.with_name(f"{base.stem}_{suffix}.yaml")
            suffix += 1
    if out_path.exists() and not args.overwrite:
        raise FileExistsError(f"目标配置已存在: {out_path}；请指定 --out 或 --overwrite")
    save_parliament(out_path, result.new_config)
    diff_path = out_path.with_name(out_path.name + ".diff.md")
    diff_path.write_text(render_diff_md(result.diff), encoding="utf-8")
    _json({
        "runId": manifest.run_id,
        "applied": True,
        "resolutionId": resolution.resolution_id,
        "configPath": str(out_path),
        "diffPath": str(diff_path),
        "version": result.new_config.version,
        "previousVersion": parliament.version,
    })
    return 0


def cmd_delete(args: argparse.Namespace) -> int:
    run_dir = Path(args.run)
    if not (run_dir / "run.json").exists():
        raise FileNotFoundError(f"不是 Council run 目录: {run_dir}")
    shutil.rmtree(run_dir)
    _json({"runId": run_dir.name, "deleted": True})
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    root = Path(args.runs)
    items = []
    if root.exists():
        for child in sorted(root.iterdir()):
            if child.is_dir() and (child / "run.json").exists():
                try:
                    items.append(_status(child))
                except Exception as exc:
                    items.append({"runId": child.name, "error": str(exc)})
    _json({"runs": items})
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="council.bridge")
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser("create")
    create.add_argument("--scenario", required=True)
    create.add_argument("--out", required=True)
    create.add_argument("--brief-json", default=None)
    create.add_argument("--run-id", default=None)
    create.add_argument("--backend", default="scripted")
    create.add_argument("--model", default="deepseek-chat")
    create.add_argument("--tally-policy", default="default")
    create.add_argument("--renderer", default="markdown")
    create.add_argument("--max-steps", type=int, default=80)
    create.set_defaults(func=cmd_create)

    start = sub.add_parser("start")
    start.add_argument("--run", required=True)
    start.set_defaults(func=cmd_start)

    status = sub.add_parser("status")
    status.add_argument("--run", required=True)
    status.set_defaults(func=cmd_status)

    inspect = sub.add_parser("inspect")
    inspect.add_argument("--run", required=True)
    inspect.set_defaults(func=cmd_inspect)

    decide = sub.add_parser("decide")
    decide.add_argument("--run", required=True)
    decide.add_argument("--decision", required=True, choices=["approve", "reject", "return"])
    decide.add_argument("--reason", default="")
    decide.set_defaults(func=cmd_decide)

    minutes = sub.add_parser("minutes")
    minutes.add_argument("--run", required=True)
    minutes.set_defaults(func=cmd_minutes)

    delete = sub.add_parser("delete")
    delete.add_argument("--run", required=True)
    delete.set_defaults(func=cmd_delete)

    advise = sub.add_parser("advise")
    advise.add_argument("--request-json", default=None)
    advise.add_argument("--request-file", default=None)
    advise.add_argument("--model", default="deepseek-chat")
    advise.add_argument("--out", default=None)
    advise.set_defaults(func=cmd_advise)

    structural_extract = sub.add_parser("structural-extract")
    structural_extract.add_argument("--run", required=True)
    structural_extract.add_argument("--model", default="deepseek-chat")
    structural_extract.set_defaults(func=cmd_structural_extract)

    structural_apply = sub.add_parser("structural-apply")
    structural_apply.add_argument("--run", required=True)
    structural_apply.add_argument("--resolution-file", default=None)
    structural_apply.add_argument("--out", default=None)
    structural_apply.add_argument("--overwrite", action="store_true")
    structural_apply.add_argument("--user-approved", action="store_true")
    structural_apply.set_defaults(func=cmd_structural_apply)

    list_cmd = sub.add_parser("list")
    list_cmd.add_argument("--runs", required=True)
    list_cmd.set_defaults(func=cmd_list)
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:
        print(f"bridge error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
