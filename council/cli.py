"""命令行入口：生成、校验、展示、扩展角色卡。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml
from pydantic import ValidationError

from .composer import ComposeError, card_similarity, compose
from .expander import suggest_expansions
from .meeting_agent import (
    AgentActionError,
    build_action_prompt,
    build_member_plan_prompt,
    parse_member_plan,
    parse_scenario_action,
    plan_actions,
)
from .meeting_engine import MeetingEngine, MeetingError, apply_user_decision
from .meeting_minutes import render_minutes_md, write_run
from .meeting_runner import LLMError, MeetingRunner
from .meeting_schema import MeetingScenario, MeetingState
from .multi_chamber_runner import (
    MultiChamberError,
    MultiChamberRunner,
    apply_multi_user_decision,
    load_multi_scenario,
    load_multi_state,
    render_multi_minutes,
    save_multi_state,
)
from .parliament_assembler import (
    ParliamentAssemblyError,
    assemble,
    diff_parliaments,
    load_parliament,
    load_request,
    save_parliament,
    validate_parliament,
)
from .parliament_modules import PRESETS, module_catalog
from .parliament_render import render_diff_md, render_parliament_md
from .persona_compiler import compile_session
from .persona_registry import (
    PersonaRegistry,
    PersonaRegistryError,
    ProceduralRoleRegistry,
    load_session_brief,
)
from .persona_render import render_persona_md, write_persona_bundle, write_session_bundle
from .plugin_manifest import PluginManifestError, load_manifest, manifest_to_dict
from .plugin_registry import PluginRegistry, PluginRegistryError, default_registry
from .plugin_runtime import PluginRuntimeError, activate_plugins
from .structural_executor import (
    ResolutionExecutor,
    StructuralApprovalRequired,
    StructuralResolutionError,
)
from .structural_schema import StructuralResolution
from .persona_research import (
    build_research_spec,
    load_persona_request,
    merge_dossier,
    save_persona_card,
    validate_persona_card,
)
from .persona_schema import PersonaDossier, PersonaResearchSpec
from .registry import Registry, RegistryError
from .render import render_card_md, write_bundle
from .schema import CouncilConfig


def load_config(path: str | Path) -> CouncilConfig:
    target = Path(path)
    data = yaml.safe_load(target.read_text(encoding="utf-8"))
    if data is None:
        raise ValueError(f"配置文件为空: {target}")
    return CouncilConfig.model_validate(data)


def _registry(args: argparse.Namespace) -> Registry:
    return Registry(getattr(args, "data_dir", None))


def cmd_list_archetypes(args: argparse.Namespace) -> int:
    registry = _registry(args)
    rows = registry.list_by_kind(args.kind)
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0
    print(f"{'key':<24} {'kind':<12} {'name':<22} {'variants'}")
    print("-" * 90)
    for row in rows:
        variants = ",".join(row["variants"]) if row["variants"] else ""
        print(f"{row['key']:<24} {row['kind']:<12} {row['name']:<22} {variants}")
    print(f"\n共 {len(rows)} 个原型。")
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    registry = _registry(args)
    cards, report = compose(config, registry=registry, auto_expand=args.expand)

    print(f"议题：{config.session.topic}")
    print(f"席位：{len(cards)}（有表决权 {sum(1 for card in cards if card.voting)}）")
    print(report.render())

    if report.errors and args.strict:
        print("\n存在错误，未写出文件（--strict）。", file=sys.stderr)
        return 1

    out_dir = Path(args.out) if args.out else Path("cards") / Path(args.config).stem
    paths = write_bundle(config.session, cards, report, out_dir)
    print(f"\n已生成：{paths['out_dir']}")
    print(f"- 名册：{paths['roster']}")
    print(f"- 角色卡：{len(paths['card_files'])} 个，位于 {Path(paths['out_dir']) / 'role_cards'}")
    print(f"- 系统提示词：{len(paths['prompt_files'])} 个，位于 {Path(paths['out_dir']) / 'system_prompts'}")
    print(f"- 校验报告：{paths['validation']}")
    return 0 if not report.errors else 1


def cmd_validate(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    registry = _registry(args)
    cards, report = compose(config, registry=registry)
    print(f"议题：{config.session.topic}")
    print(f"议员：{len(cards)}（有表决权 {sum(1 for card in cards if card.voting)}）")
    print(report.render())
    return 0 if report.ok else 1


def cmd_show(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    registry = _registry(args)
    cards, _ = compose(config, registry=registry)
    for card in cards:
        if card.id == args.id:
            print(render_card_md(card))
            return 0
    print(f"未找到议员 id: {args.id}；可用: {[card.id for card in cards]}", file=sys.stderr)
    return 1


def cmd_expand(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    registry = _registry(args)
    cards, _ = compose(config, registry=registry)
    proposals = suggest_expansions(
        config.session.topic,
        cards,
        max_new=args.max,
        registry=registry,
    )
    if args.json:
        print(json.dumps([proposal.model_dump() for proposal in proposals], ensure_ascii=False, indent=2))
    else:
        print(f"议题：{config.session.topic}")
        print(f"现有议员：{', '.join(card.name for card in cards)}")
        print(f"\n建议补充 {len(proposals)} 席：\n")
        for index, proposal in enumerate(proposals, start=1):
            print(f"{index}. {proposal.name}（{proposal.archetype}）· {proposal.domain_label}")
            print(f"   理由：{proposal.reason}")
            print(f"   建议 id：{proposal.suggested_id}\n")
        if proposals:
            print("YAML 片段：\n")
            print("members:")
            for proposal in proposals:
                member = proposal.to_member()
                print(f"  - id: {member['id']}")
                print(f"    archetype: {member['archetype']}")
                print(f"    name: {member['name']}")

    if args.write_config:
        raw = yaml.safe_load(Path(args.config).read_text(encoding="utf-8")) or {}
        members = raw.get("members") or []
        existing_ids = {str(member.get("id")) for member in members if isinstance(member, dict)}
        for proposal in proposals:
            member = proposal.to_member()
            while member["id"] in existing_ids:
                member["id"] = member["id"] + "_2"
            existing_ids.add(member["id"])
            members.append(member)
        raw["members"] = members
        target = Path(args.write_config)
        target.write_text(
            yaml.safe_dump(raw, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
        print(f"已写入扩展后的配置：{target}")
    return 0


def cmd_similarity(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    registry = _registry(args)
    cards, _ = compose(config, registry=registry)
    ids = [card.id for card in cards]
    print("相似度矩阵（1.00 表示几乎相同）：")
    print("".ljust(22) + "".join(f"{card.id[:10]:>12}" for card in cards))
    for left in cards:
        row = f"{left.id[:20]:<22}"
        for right in cards:
            row += f"{card_similarity(left, right):>12.3f}"
        print(row)

    print(f"\n相似度 >= {args.threshold} 的配对：")
    found = False
    for index, left in enumerate(cards):
        for right in cards[index + 1 :]:
            score = card_similarity(left, right)
            if score >= args.threshold:
                found = True
                print(f"- {left.name} / {right.name}: {score:.3f}")
    if not found:
        print("- 无")
    return 0


def _persona_registries(args: argparse.Namespace) -> tuple[PersonaRegistry, ProceduralRoleRegistry]:
    persona_dir = getattr(args, "persona_dir", None)
    data_dir = getattr(args, "data_dir", None)
    if persona_dir:
        personas = PersonaRegistry(persona_dir)
        procedural_path = Path(persona_dir).parent / "procedural" / "roles.yaml"
        return personas, ProceduralRoleRegistry(procedural_path)
    if data_dir:
        base = Path(data_dir)
        return PersonaRegistry(base / "personas"), ProceduralRoleRegistry(base / "procedural" / "roles.yaml")
    return PersonaRegistry(), ProceduralRoleRegistry()


def cmd_persona_list(args: argparse.Namespace) -> int:
    personas, _ = _persona_registries(args)
    if personas.errors:
        print("人物库加载问题：", file=sys.stderr)
        for error in personas.errors:
            print(f"- {error}", file=sys.stderr)
    rows = personas.list()
    if args.json:
        print(json.dumps([card.model_dump() for card in rows], ensure_ascii=False, indent=2))
        return 0 if not personas.errors else 1
    print(f"{'id':<20} {'name':<24} {'mode':<10} {'sources':>7} {'confidence':<12}")
    print("-" * 86)
    for card in rows:
        print(
            f"{card.id:<20} {card.name:<24} {card.mode:<10} "
            f"{len(card.source_canon):>7} {card.fidelity.confidence:<12}"
        )
    print(f"\n共 {len(rows)} 个人物内核。")
    return 0 if not personas.errors else 1


def cmd_persona_show(args: argparse.Namespace) -> int:
    personas, _ = _persona_registries(args)
    card = personas.get(args.id)
    print(render_persona_md(card))
    return 0


def cmd_persona_validate(args: argparse.Namespace) -> int:
    personas, _ = _persona_registries(args)
    if personas.errors:
        for error in personas.errors:
            print(f"ERROR {error}")
    all_ok = not personas.errors
    for card in personas.list():
        report = validate_persona_card(card)
        print(f"\n## {card.id} — {card.name}")
        print(report.render())
        all_ok = all_ok and report.ok
    return 0 if all_ok else 1


def cmd_persona_export(args: argparse.Namespace) -> int:
    personas, _ = _persona_registries(args)
    cards = personas.list()
    paths = write_persona_bundle(cards, args.out)
    print(f"已导出 {len(cards)} 个人物内核到 {paths['out_dir']}")
    print(f"- Markdown：{len(paths['card_files'])} 个")
    print(f"- JSON：{paths['personas_json']}")
    return 0


def cmd_persona_spec(args: argparse.Namespace) -> int:
    request = load_persona_request(args.request)
    spec = build_research_spec(request)
    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        yaml.safe_dump([spec.model_dump()], allow_unicode=True, sort_keys=False, width=120),
        encoding="utf-8",
    )
    print(f"已生成研究模板：{target}")
    print(f"- 人物：{spec.name}（{spec.persona_id}）")
    print(f"- 优先级：{spec.priority}")
    print(f"- 研究问题：{len(spec.research_questions)} 个")
    print(f"- 来源要求：{len(spec.required_sources)} 条")
    return 0


def _load_spec(path: str) -> PersonaResearchSpec:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if isinstance(raw, list):
        raw = raw[0] if raw else None
    if raw is None:
        raise ValueError(f"研究模板为空: {path}")
    return PersonaResearchSpec.model_validate(raw)


def _load_dossier(path: str) -> PersonaDossier:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if isinstance(raw, list):
        raw = raw[0] if raw else None
    if raw is None:
        raise ValueError(f"研究档案为空: {path}")
    return PersonaDossier.model_validate(raw)


def cmd_persona_merge(args: argparse.Namespace) -> int:
    spec = _load_spec(args.spec)
    dossier = _load_dossier(args.dossier)
    if dossier.status == "needs_user" and not args.allow_open:
        print(
            "研究档案标记为 needs_user：请先询问用户/Lead，再合并；"
            "如确认可以先合并，使用 --allow-open。",
            file=sys.stderr,
        )
        return 3
    card, report = merge_dossier(spec, dossier)
    print(report.render())
    if card is None:
        print("存在错误，未生成人物卡。", file=sys.stderr)
        return 1
    target = save_persona_card(args.out, card)
    print(f"\n已生成人物卡：{target}")
    if report.warnings:
        print(f"注意：有 {len(report.warnings)} 条警告，建议人工复核后再使用。")
    return 0


def cmd_persona_dossier_schema(args: argparse.Namespace) -> int:
    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(PersonaDossier.model_json_schema(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"已生成 PersonaDossier Schema：{target}")
    return 0


def cmd_session_compile(args: argparse.Namespace) -> int:
    brief = load_session_brief(args.brief)
    personas, procedural = _persona_registries(args)
    prompts, report = compile_session(brief, personas, procedural)
    print(f"议题：{brief.topic}")
    print(f"议程类型：{brief.agenda_type}")
    print(f"席位：{len(prompts)}（有表决权 {sum(1 for prompt in prompts if prompt.voting)}）")
    print(report.render())
    if report.errors:
        print("\n存在错误，未写出文件。", file=sys.stderr)
        return 1
    out_dir = Path(args.out) if args.out else Path("sessions") / brief.id
    paths = write_session_bundle(brief, prompts, report, out_dir)
    print(f"\n已生成会话包：{paths['out_dir']}")
    print(f"- 名册：{paths['roster']}")
    print(f"- 提示词：{len(paths['prompt_files'])} 个，位于 {Path(paths['out_dir']) / 'prompts'}")
    print(f"- PositionBrief Schema：{paths['position_schema']}")
    print(f"- 校验报告：{paths['validation']}")
    return 0 if not report.errors else 1


def cmd_session_validate(args: argparse.Namespace) -> int:
    brief = load_session_brief(args.brief)
    personas, procedural = _persona_registries(args)
    prompts, report = compile_session(brief, personas, procedural)
    print(f"议题：{brief.topic}")
    print(f"席位：{len(prompts)}（有表决权 {sum(1 for prompt in prompts if prompt.voting)}）")
    print(report.render())
    return 0 if report.ok else 1


def cmd_parliament_presets(args: argparse.Namespace) -> int:
    rows = []
    for name, preset in sorted(PRESETS.items()):
        rows.append(
            {
                "preset": name,
                "description": preset.get("description", ""),
                "chambers": preset.get("chambers", []),
                "tracks": preset.get("tracks", []),
            }
        )
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0
    print(f"{'preset':<14} {'chambers':<40} description")
    print("-" * 100)
    for row in rows:
        print(f"{row['preset']:<14} {', '.join(row['chambers']):<40} {row['description']}")
    return 0


def cmd_parliament_modules(args: argparse.Namespace) -> int:
    catalog = module_catalog()
    if args.json:
        print(json.dumps(catalog, ensure_ascii=False, indent=2))
        return 0
    for kind, names in catalog.items():
        print(f"{kind}:")
        for name in names:
            print(f"  - {name}")
    return 0


def cmd_parliament_assemble(args: argparse.Namespace) -> int:
    request = load_request(args.request)
    config, report = assemble(request)
    print(f"请求：{request.id} · preset={request.preset}")
    print(report.render())
    if config is None:
        print("组装失败，未写出文件。", file=sys.stderr)
        return 1
    if report.errors and not args.force:
        print("\n存在错误，未写出文件（--force 可强制写出）。", file=sys.stderr)
        return 1

    out = Path(args.out)
    save_parliament(out, config)
    print(f"\n已写出议会配置：{out}")
    print(f"- 议事厅：{len(config.chambers)} 个")
    print(f"- 轨道：{len(config.tracks)} 个")

    if args.base:
        base_config = load_parliament(args.base)
        diff = diff_parliaments(base_config, config)
        print(f"\n相对 {args.base} 的变化：{diff.summary}")
        diff_md = render_diff_md(diff)
        print(diff_md)
        diff_path = out.with_suffix(out.suffix + ".diff.md")
        diff_path.write_text(diff_md, encoding="utf-8")
        print(f"差异报告：{diff_path}")
    return 0


def cmd_parliament_validate(args: argparse.Namespace) -> int:
    config = load_parliament(args.config)
    report = validate_parliament(config)
    print(f"议会：{config.name}（{config.id}）")
    print(f"议事厅：{len(config.chambers)} · 轨道：{len(config.tracks)}")
    print(report.render())
    return 0 if report.ok else 1


def cmd_parliament_show(args: argparse.Namespace) -> int:
    config = load_parliament(args.config)
    print(render_parliament_md(config))
    return 0


def cmd_parliament_diff(args: argparse.Namespace) -> int:
    before = load_parliament(args.old)
    after = load_parliament(args.new)
    diff = diff_parliaments(before, after)
    if args.json:
        print(json.dumps(diff.model_dump(), ensure_ascii=False, indent=2))
    else:
        print(render_diff_md(diff))
    return 0


def _resolve_scenario_path(value: str) -> Path:
    target = Path(value)
    if target.exists():
        return target
    try:
        return default_registry().scenario_path(target.stem)
    except PluginRegistryError:
        return target


def _load_scenario(path: str) -> MeetingScenario:
    target = _resolve_scenario_path(path)
    raw = yaml.safe_load(target.read_text(encoding="utf-8"))
    if raw is None:
        raise ValueError(f"会议场景为空: {target}")
    return MeetingScenario.model_validate(raw)


def _resolve_parliament_path(scenario_path: str, value: str) -> Path:
    target = Path(value)
    if target.is_absolute() and target.exists():
        return target
    candidates = [
        target,
        Path(scenario_path).parent / target,
        Path(scenario_path).parent.parent / target,
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    try:
        return default_registry().parliament_path(target.stem)
    except PluginRegistryError as exc:
        raise FileNotFoundError(f"找不到议会配置: {value}") from exc


def _load_state(path: str) -> MeetingState:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return MeetingState.model_validate(raw)


def cmd_meeting_run(args: argparse.Namespace) -> int:
    scenario = _load_scenario(args.scenario)
    parliament = load_parliament(_resolve_parliament_path(args.scenario, scenario.parliament))
    engine = MeetingEngine(scenario, parliament)
    try:
        state = engine.run()
    except MeetingError as exc:
        write_run(args.out, engine.state)
        print(f"会议失败：{exc}", file=sys.stderr)
        return 1

    paths = write_run(args.out, state)
    print(f"会议：{state.topic}")
    print(f"阶段：{state.stage_id} · phase={state.phase}")
    print(f"草案：v{state.draft.version} · {state.draft.version_hash()}")
    print(f"表决：{len(state.votes)} 次 · 事件：{len(state.events)} 条")
    if state.result:
        print(
            f"结果：{state.result.outcome}（赞成 {state.result.yes} / 反对 {state.result.no} / "
            f"弃权 {state.result.abstain}）"
        )
    print(f"\n已生成：{paths['out_dir']}")
    print(f"- 纪要：{paths['minutes']}")
    print(f"- 状态：{paths['state']}")
    print(f"- 事件：{paths['events']}")
    if state.phase == "awaiting_user":
        print("\n等待用户批准：运行 meeting decide --state ... --decision approve|reject|return")
    return 0


def cmd_meeting_show(args: argparse.Namespace) -> int:
    state = _load_state(args.state)
    print(render_minutes_md(state))
    return 0


def cmd_meeting_decide(args: argparse.Namespace) -> int:
    state = _load_state(args.state)
    state = apply_user_decision(state, args.decision, args.reason)
    out_dir = Path(args.state).parent
    paths = write_run(out_dir, state)
    print(f"用户决定：{args.decision}")
    print(f"最终结果：{state.result.outcome if state.result else 'unknown'}")
    print(f"纪要：{paths['minutes']}")
    return 0


def cmd_meeting_validate(args: argparse.Namespace) -> int:
    scenario = _load_scenario(args.scenario)
    parliament = load_parliament(_resolve_parliament_path(args.scenario, scenario.parliament))
    engine = MeetingEngine(scenario, parliament)
    print(f"会议：{scenario.session_id} · {scenario.topic}")
    print(f"议事厅：{engine.chamber.id} · 轨道：{engine.track.id}")
    print(f"参与者：{len(engine.participants)}（有表决权 {len(engine.voting_participants)}）")
    print(f"法定人数：{engine.quorum_required()} / {engine.expected_seats()}")
    print(f"阶段：{' → '.join(stage.id for stage in engine.chamber.stages)}")
    if not scenario.script:
        print("WARN 场景没有 script，只能校验配置。")
    return 0


def cmd_meeting_prompt(args: argparse.Namespace) -> int:
    state = _load_state(args.state)
    personas, _ = _persona_registries(args)
    participant = next((item for item in state.participants if item.id == args.actor), None)
    if participant is None:
        print(f"未知参与者: {args.actor}；可用: {[item.id for item in state.participants]}", file=sys.stderr)
        return 1
    persona = None
    if participant.persona_id:
        try:
            persona = personas.get(participant.persona_id)
        except Exception as exc:
            print(f"读取人物内核失败: {exc}", file=sys.stderr)
            return 1
    if args.mode == "action":
        print(build_action_prompt(state, args.actor, persona))
    else:
        print(build_member_plan_prompt(state, args.actor, persona))
    return 0


def cmd_meeting_act(args: argparse.Namespace) -> int:
    state = _load_state(args.state)
    if args.stdin:
        text = sys.stdin.read()
    elif args.action_file:
        text = Path(args.action_file).read_text(encoding="utf-8")
    elif args.action_json:
        text = args.action_json
    else:
        print("需要 --action-json、--action-file 或 --stdin", file=sys.stderr)
        return 1
    action = parse_scenario_action(text)
    if args.actor:
        if action.actor and action.actor != args.actor:
            print(f"动作 actor={action.actor} 与 --actor={args.actor} 不一致", file=sys.stderr)
            return 1
        action.actor = args.actor
    engine = MeetingEngine.from_state(state, state.parliament)
    try:
        engine.execute(action)
    except MeetingError as exc:
        write_run(Path(args.state).parent, engine.state)
        print(f"动作失败：{exc}", file=sys.stderr)
        return 1
    paths = write_run(Path(args.state).parent, engine.state)
    print(f"动作：{action.action} · actor={action.actor or '-'}")
    print(f"阶段：{engine.state.stage_id} · phase={engine.state.phase}")
    if engine.state.result:
        print(f"结果：{engine.state.result.outcome}")
    print(f"纪要：{paths['minutes']}")
    return 0


def cmd_meeting_plan_actions(args: argparse.Namespace) -> int:
    """把 Agent 返回的 MemberPlan 展开为动作列表，供人工/Lead 编排。"""
    text = Path(args.plan_file).read_text(encoding="utf-8")
    plan = parse_member_plan(text)
    actions = plan_actions(plan, args.actor)
    print(json.dumps([action.model_dump(exclude_none=True) for action in actions], ensure_ascii=False, indent=2))
    return 0


def _plugin_components(args: argparse.Namespace):
    runtime = activate_plugins(allow_code=getattr(args, "allow_code", False))
    runtime.require_ok()
    try:
        backend = runtime.create_backend(getattr(args, "backend", "deepseek"), model=args.model)
    except TypeError as exc:
        raise PluginRuntimeError(
            f"后端 {getattr(args, 'backend', 'deepseek')} 需要额外参数（CLI 只支持 deepseek）"
        ) from exc
    policy = runtime.get_policy(getattr(args, "tally_policy", "default"))
    renderer = runtime.get_renderer(getattr(args, "renderer", "markdown"))
    return backend, policy, renderer


def cmd_meeting_auto(args: argparse.Namespace) -> int:
    scenario = _load_scenario(args.scenario)
    parliament = load_parliament(_resolve_parliament_path(args.scenario, scenario.parliament))
    backend, policy, renderer = _plugin_components(args)
    runner = MeetingRunner(
        scenario,
        parliament,
        backend,
        out_dir=Path(args.out),
        max_steps=args.max_steps,
        tally_policy=policy,
        renderer=renderer,
    )
    state = runner.run()
    print(f"会议：{state.topic}")
    print(f"阶段：{state.stage_id} · phase={state.phase}")
    print(f"Agent 调用：{len(runner.calls)} 次 · 动作：{runner.steps} 个")
    if state.result:
        print(
            f"结果：{state.result.outcome}（赞成 {state.result.yes} / 反对 {state.result.no} / "
            f"弃权 {state.result.abstain}）"
        )
    print(f"\n已生成：{Path(args.out) / 'meeting'}")
    print(f"- 纪要：{Path(args.out) / 'meeting' / 'minutes.md'}")
    print(f"- Agent 调用：{Path(args.out) / 'agent_calls.jsonl'}")
    if state.phase == "awaiting_user":
        print("\n等待用户批准：运行 meeting decide --state ... --decision approve|reject|return")
    return 0 if state.phase in {"awaiting_user", "completed"} else 1


def cmd_meeting_auto_track(args: argparse.Namespace) -> int:
    scenario = load_multi_scenario(args.scenario)
    parliament = load_parliament(_resolve_parliament_path(args.scenario, scenario.parliament))
    backend, policy, renderer = _plugin_components(args)
    runner = MultiChamberRunner(
        scenario,
        parliament,
        backend,
        out_dir=Path(args.out),
        max_steps_per_chamber=args.max_steps,
        tally_policy=policy,
        renderer=renderer,
    )
    state = runner.run()
    print(f"跨厅会议：{state.topic}")
    print(f"轨道：{state.track_id} · phase={state.phase} · outcome={state.outcome}")
    for run in state.chamber_runs:
        print(
            f"- {run.chamber_id}: {run.outcome} · v{run.draft_version} · "
            f"赞成 {run.yes} / 反对 {run.no} / 弃权 {run.abstain}"
        )
    print(f"\n已生成：{Path(args.out)}")
    print(f"- 纪要：{Path(args.out) / 'minutes.md'}")
    print(f"- 状态：{Path(args.out) / 'multi_state.json'}")
    if state.phase == "awaiting_user":
        print("\n等待用户批准：运行 meeting decide-track --state ... --decision approve|reject|return")
    return 0 if state.phase in {"awaiting_user", "completed"} else 1


def cmd_meeting_show_track(args: argparse.Namespace) -> int:
    state = load_multi_state(args.state)
    print(render_multi_minutes(state))
    return 0


def cmd_meeting_decide_track(args: argparse.Namespace) -> int:
    state = load_multi_state(args.state)
    state = apply_multi_user_decision(state, args.decision, args.reason)
    out = Path(args.state).parent
    save_multi_state(Path(args.state), state)
    (out / "minutes.md").write_text(render_multi_minutes(state), encoding="utf-8")
    print(f"用户决定：{args.decision}")
    print(f"最终结果：{state.outcome}")
    print(f"纪要：{out / 'minutes.md'}")
    return 0


def cmd_plugin_list(args: argparse.Namespace) -> int:
    registry = PluginRegistry()
    records = registry.list(args.kind)
    if args.json:
        print(json.dumps([record.manifest.model_dump(mode="json", exclude_none=True) | {
            "root": str(record.root),
            "source": record.source,
            "priority": record.priority,
        } for record in records], ensure_ascii=False, indent=2))
        return 0 if not registry.errors else 1
    print(f"插件数量：{len(records)}")
    for record in records:
        print(
            f"- {record.id} {record.manifest.version} [{record.manifest.kind}] "
            f"{record.manifest.name} ({record.source})"
        )
    if registry.conflicts:
        print("\n冲突/覆盖：")
        for item in registry.conflicts:
            print(f"- {item}")
    if registry.errors:
        print("\n错误：")
        for item in registry.errors:
            print(f"- {item}")
        return 1
    return 0


def cmd_plugin_validate(args: argparse.Namespace) -> int:
    registry = PluginRegistry()
    problems = registry.validate()
    runtime = activate_plugins()
    problems.extend(runtime.errors)
    if problems:
        print("插件校验失败：")
        for item in problems:
            print(f"- {item}")
        return 1
    print(f"插件校验通过：{len(registry.list())} 个插件（{sum(1 for item in runtime.loaded if item.active)} 个代码插件已激活）")
    return 0


def cmd_plugin_path(args: argparse.Namespace) -> int:
    registry = PluginRegistry()
    if args.kind == "parliament":
        print(registry.parliament_path(args.name))
    elif args.kind == "scenario":
        print(registry.scenario_path(args.name))
    else:
        raise PluginRegistryError(f"不支持的 --kind: {args.kind}")
    return 0


def cmd_plugin_lock(args: argparse.Namespace) -> int:
    registry = PluginRegistry()
    problems = registry.validate()
    if problems:
        print("拒绝生成锁文件：插件校验失败")
        for item in problems:
            print(f"- {item}")
        return 1
    target = registry.write_lock(args.out)
    print(f"已写出锁文件：{target}")
    print(f"- 插件数：{len(registry.list())}")
    return 0


def cmd_plugin_verify(args: argparse.Namespace) -> int:
    registry = PluginRegistry()
    problems = registry.verify_lock(args.lock)
    if problems:
        print("锁文件校验失败：")
        for item in problems:
            print(f"- {item}")
        return 1
    print(f"锁文件校验通过：{len(registry.list())} 个插件")
    return 0


def _load_structural_resolution(path: str) -> StructuralResolution:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if raw is None:
        raise ValueError(f"结构决议为空: {path}")
    return StructuralResolution.model_validate(raw)


def cmd_structural_validate(args: argparse.Namespace) -> int:
    resolution = _load_structural_resolution(args.resolution_file)
    parliament = load_parliament(args.parliament)
    problems = ResolutionExecutor().validate(resolution, parliament)
    if problems:
        print("结构决议校验失败：")
        for item in problems:
            print(f"- {item}")
        return 1
    print("结构决议校验通过")
    print(f"- resolution: {resolution.resolution_id}")
    print(f"- changes: {len(resolution.changes)}")
    return 0


def cmd_structural_apply(args: argparse.Namespace) -> int:
    resolution = _load_structural_resolution(args.resolution_file)
    parliament = load_parliament(args.parliament)
    executor = ResolutionExecutor()
    try:
        result = executor.apply(resolution, parliament, user_approved=args.user_approved)
    except StructuralApprovalRequired as exc:
        print(f"需要用户批准：{exc}")
        print("请先查看/确认结构变更，再带 --user-approved 重试。")
        return 2
    except StructuralResolutionError as exc:
        print(f"结构决议失败：{exc}")
        return 1
    save_parliament(args.out, result.new_config)
    diff_path = Path(args.diff_out) if args.diff_out else Path(args.out + ".diff.md")
    diff_path.write_text(render_diff_md(result.diff), encoding="utf-8")
    print(f"已应用结构决议：{resolution.resolution_id}")
    print(f"- 新配置：{args.out}")
    print(f"- diff：{diff_path}")
    print(f"- 版本：{parliament.version} → {result.new_config.version}")
    if result.warnings:
        print("- 警告：")
        for item in result.warnings:
            print(f"  - {item}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="council",
        description="议会式多 Agent：人物内核 + 会议简报",
    )
    parser.add_argument("--data-dir", default=None, help="自定义角色数据目录（默认使用内置 data/）")
    parser.add_argument("--persona-dir", default=None, help="自定义人物内核目录（默认使用内置 data/personas/）")
    subparsers = parser.add_subparsers(dest="command", required=True)

    list_parser = subparsers.add_parser("list-archetypes", help="列出可用角色原型")
    list_parser.add_argument(
        "--kind",
        choices=["meeting", "historical", "party", "custom", "stakeholder"],
        default=None,
        help="只列出某一类",
    )
    list_parser.add_argument("--json", action="store_true")
    list_parser.set_defaults(func=cmd_list_archetypes)

    build_parser_cmd = subparsers.add_parser("build", help="生成角色卡")
    build_parser_cmd.add_argument("--config", required=True)
    build_parser_cmd.add_argument("--out", default=None)
    build_parser_cmd.add_argument("--expand", type=int, default=0, help="自动补充 N 个建议席位")
    build_parser_cmd.add_argument("--strict", action="store_true", help="有错误时不写文件")
    build_parser_cmd.set_defaults(func=cmd_build)

    validate_parser = subparsers.add_parser("validate", help="只校验，不写文件")
    validate_parser.add_argument("--config", required=True)
    validate_parser.set_defaults(func=cmd_validate)

    show_parser = subparsers.add_parser("show", help="打印某位议员的角色卡")
    show_parser.add_argument("--config", required=True)
    show_parser.add_argument("--id", required=True)
    show_parser.set_defaults(func=cmd_show)

    expand_parser = subparsers.add_parser("expand", help="根据议题建议补充席位")
    expand_parser.add_argument("--config", required=True)
    expand_parser.add_argument("--max", type=int, default=3)
    expand_parser.add_argument("--json", action="store_true")
    expand_parser.add_argument("--write-config", default=None, help="把建议席位写入新的配置")
    expand_parser.set_defaults(func=cmd_expand)

    sim_parser = subparsers.add_parser("similarity", help="检查议员同质化")
    sim_parser.add_argument("--config", required=True)
    sim_parser.add_argument("--threshold", type=float, default=0.82)
    sim_parser.set_defaults(func=cmd_similarity)

    # ---- 新模型：人物内核 + 会议简报 -------------------------------------
    persona_parser = subparsers.add_parser("persona", help="人物内核：研究、校验、展示")
    persona_sub = persona_parser.add_subparsers(dest="persona_command", required=True)

    p_list = persona_sub.add_parser("list", help="列出人物内核")
    p_list.add_argument("--json", action="store_true")
    p_list.set_defaults(func=cmd_persona_list)

    p_show = persona_sub.add_parser("show", help="打印某个人物内核")
    p_show.add_argument("--id", required=True)
    p_show.set_defaults(func=cmd_persona_show)

    p_validate = persona_sub.add_parser("validate", help="校验所有人物内核")
    p_validate.set_defaults(func=cmd_persona_validate)

    p_export = persona_sub.add_parser("export", help="导出人物内核 Markdown/JSON")
    p_export.add_argument("--out", required=True)
    p_export.set_defaults(func=cmd_persona_export)

    p_spec = persona_sub.add_parser("spec", help="生成人物研究模板（发给子 agent）")
    p_spec.add_argument("--request", required=True, help="人物请求 YAML")
    p_spec.add_argument("--out", required=True, help="输出研究模板 YAML")
    p_spec.set_defaults(func=cmd_persona_spec)

    p_merge = persona_sub.add_parser("merge", help="合并研究模板与研究档案为人物内核")
    p_merge.add_argument("--spec", required=True)
    p_merge.add_argument("--dossier", required=True)
    p_merge.add_argument("--out", required=True, help="输出人物卡 YAML")
    p_merge.add_argument(
        "--allow-open",
        action="store_true",
        help="允许合并 status=needs_user 的研究档案（默认先询问用户）",
    )
    p_merge.set_defaults(func=cmd_persona_merge)

    p_schema = persona_sub.add_parser("dossier-schema", help="导出 PersonaDossier JSON Schema")
    p_schema.add_argument("--out", required=True)
    p_schema.set_defaults(func=cmd_persona_dossier_schema)

    session_parser = subparsers.add_parser("session", help="会议简报：编译运行时提示词")
    session_sub = session_parser.add_subparsers(dest="session_command", required=True)

    s_compile = session_sub.add_parser("compile", help="编译会议提示词")
    s_compile.add_argument("--brief", required=True)
    s_compile.add_argument("--out", default=None)
    s_compile.set_defaults(func=cmd_session_compile)

    s_validate = session_sub.add_parser("validate", help="只校验会议简报，不写文件")
    s_validate.add_argument("--brief", required=True)
    s_validate.set_defaults(func=cmd_session_validate)

    parliament_parser = subparsers.add_parser("parliament", help="模块化议会结构：预置、组装、校验、差异")
    parliament_sub = parliament_parser.add_subparsers(dest="parliament_command", required=True)

    p_presets = parliament_sub.add_parser("presets", help="列出预置模板")
    p_presets.add_argument("--json", action="store_true")
    p_presets.set_defaults(func=cmd_parliament_presets)

    p_modules = parliament_sub.add_parser("modules", help="列出可组装模块")
    p_modules.add_argument("--json", action="store_true")
    p_modules.set_defaults(func=cmd_parliament_modules)

    p_assemble = parliament_sub.add_parser("assemble", help="按请求组装议会")
    p_assemble.add_argument("--request", required=True)
    p_assemble.add_argument("--out", required=True)
    p_assemble.add_argument("--base", default=None, help="可选：旧配置，用于输出结构差异")
    p_assemble.add_argument("--force", action="store_true", help="有校验错误时仍写出")
    p_assemble.set_defaults(func=cmd_parliament_assemble)

    p_validate = parliament_sub.add_parser("validate", help="校验议会配置")
    p_validate.add_argument("--config", required=True)
    p_validate.set_defaults(func=cmd_parliament_validate)

    p_show = parliament_sub.add_parser("show", help="用 Markdown 展示议会结构")
    p_show.add_argument("--config", required=True)
    p_show.set_defaults(func=cmd_parliament_show)

    p_diff = parliament_sub.add_parser("diff", help="比较两份议会配置")
    p_diff.add_argument("--old", required=True)
    p_diff.add_argument("--new", required=True)
    p_diff.add_argument("--json", action="store_true")
    p_diff.set_defaults(func=cmd_parliament_diff)

    meeting_parser = subparsers.add_parser("meeting", help="会议运行时：dry run、纪要、用户决定")
    meeting_sub = meeting_parser.add_subparsers(dest="meeting_command", required=True)

    m_run = meeting_sub.add_parser("run", help="按场景脚本运行一次会议")
    m_run.add_argument("--scenario", required=True)
    m_run.add_argument("--out", required=True)
    m_run.set_defaults(func=cmd_meeting_run)

    m_show = meeting_sub.add_parser("show", help="打印会议纪要")
    m_show.add_argument("--state", required=True)
    m_show.set_defaults(func=cmd_meeting_show)

    m_decide = meeting_sub.add_parser("decide", help="对等待用户批准的会议作出决定")
    m_decide.add_argument("--state", required=True)
    m_decide.add_argument("--decision", required=True, choices=["approve", "reject", "return"])
    m_decide.add_argument("--reason", default="")
    m_decide.set_defaults(func=cmd_meeting_decide)

    m_validate = meeting_sub.add_parser("validate", help="校验场景与议会配置，不运行")
    m_validate.add_argument("--scenario", required=True)
    m_validate.set_defaults(func=cmd_meeting_validate)

    m_prompt = meeting_sub.add_parser("prompt", help="为某位参与者生成 Agent 提示词")
    m_prompt.add_argument("--state", required=True)
    m_prompt.add_argument("--actor", required=True)
    m_prompt.add_argument("--mode", choices=["plan", "action"], default="plan")
    m_prompt.set_defaults(func=cmd_meeting_prompt)

    m_act = meeting_sub.add_parser("act", help="把 Agent 返回的动作写回会议状态")
    m_act.add_argument("--state", required=True)
    m_act.add_argument("--actor", default=None)
    m_act.add_argument("--action-json", default=None)
    m_act.add_argument("--action-file", default=None)
    m_act.add_argument("--stdin", action="store_true")
    m_act.set_defaults(func=cmd_meeting_act)

    m_plan = meeting_sub.add_parser("plan-actions", help="把 MemberPlan 展开为动作 JSON 列表")
    m_plan.add_argument("--plan-file", required=True)
    m_plan.add_argument("--actor", required=True)
    m_plan.set_defaults(func=cmd_meeting_plan_actions)

    m_auto = meeting_sub.add_parser("auto", help="自动循环：调度 Agent 直到用户批准或结束")
    m_auto.add_argument("--scenario", required=True)
    m_auto.add_argument("--out", required=True)
    m_auto.add_argument("--model", default="deepseek-chat")
    m_auto.add_argument("--backend", default="deepseek")
    m_auto.add_argument("--tally-policy", default="default")
    m_auto.add_argument("--renderer", default="markdown")
    m_auto.add_argument("--allow-code", action="store_true", help="允许加载非 builtin 代码插件")
    m_auto.add_argument("--max-steps", type=int, default=80)
    m_auto.set_defaults(func=cmd_meeting_auto)

    m_auto_track = meeting_sub.add_parser("auto-track", help="跨厅自动循环：按 Track 的 chamber 序列运行")
    m_auto_track.add_argument("--scenario", required=True)
    m_auto_track.add_argument("--out", required=True)
    m_auto_track.add_argument("--model", default="deepseek-chat")
    m_auto_track.add_argument("--backend", default="deepseek")
    m_auto_track.add_argument("--tally-policy", default="default")
    m_auto_track.add_argument("--renderer", default="markdown")
    m_auto_track.add_argument("--allow-code", action="store_true", help="允许加载非 builtin 代码插件")
    m_auto_track.add_argument("--max-steps", type=int, default=80)
    m_auto_track.set_defaults(func=cmd_meeting_auto_track)

    m_show_track = meeting_sub.add_parser("show-track", help="打印跨厅会议纪要")
    m_show_track.add_argument("--state", required=True)
    m_show_track.set_defaults(func=cmd_meeting_show_track)

    m_decide_track = meeting_sub.add_parser("decide-track", help="对跨厅会议作最终用户决定")
    m_decide_track.add_argument("--state", required=True)
    m_decide_track.add_argument("--decision", required=True, choices=["approve", "reject", "return"])
    m_decide_track.add_argument("--reason", default="")
    m_decide_track.set_defaults(func=cmd_meeting_decide_track)

    plugin_parser = subparsers.add_parser("plugin", help="插件：发现、校验、取路径、锁文件")
    plugin_sub = plugin_parser.add_subparsers(dest="plugin_command", required=True)

    pl_list = plugin_sub.add_parser("list", help="列出已发现插件")
    pl_list.add_argument("--kind", default=None)
    pl_list.add_argument("--json", action="store_true")
    pl_list.set_defaults(func=cmd_plugin_list)

    pl_validate = plugin_sub.add_parser("validate", help="校验插件 manifest 与数据文件")
    pl_validate.set_defaults(func=cmd_plugin_validate)

    pl_path = plugin_sub.add_parser("path", help="打印插件数据文件路径")
    pl_path.add_argument("--kind", required=True, choices=["parliament", "scenario"])
    pl_path.add_argument("--name", required=True)
    pl_path.set_defaults(func=cmd_plugin_path)

    pl_lock = plugin_sub.add_parser("lock", help="生成 council.lock.yaml")
    pl_lock.add_argument("--out", default="council.lock.yaml")
    pl_lock.set_defaults(func=cmd_plugin_lock)

    pl_verify = plugin_sub.add_parser("verify", help="校验 council.lock.yaml")
    pl_verify.add_argument("--lock", default="council.lock.yaml")
    pl_verify.set_defaults(func=cmd_plugin_verify)

    structural_parser = subparsers.add_parser("structural", help="结构决议：校验、应用、diff")
    structural_sub = structural_parser.add_subparsers(dest="structural_command", required=True)

    st_validate = structural_sub.add_parser("validate", help="校验结构决议（不写配置）")
    st_validate.add_argument("--resolution-file", required=True)
    st_validate.add_argument("--parliament", required=True)
    st_validate.set_defaults(func=cmd_structural_validate)

    st_apply = structural_sub.add_parser("apply", help="应用结构决议（需 --user-approved）")
    st_apply.add_argument("--resolution-file", required=True)
    st_apply.add_argument("--parliament", required=True)
    st_apply.add_argument("--out", required=True)
    st_apply.add_argument("--diff-out", default=None)
    st_apply.add_argument("--user-approved", action="store_true")
    st_apply.set_defaults(func=cmd_structural_apply)

    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (
        ComposeError,
        RegistryError,
        PersonaRegistryError,
        ParliamentAssemblyError,
        MeetingError,
        AgentActionError,
        LLMError,
        MultiChamberError,
        PluginManifestError,
        PluginRegistryError,
        PluginRuntimeError,
        ValidationError,
        ValueError,
        FileNotFoundError,
    ) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
