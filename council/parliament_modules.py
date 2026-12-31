"""可复用的议会模块与预置模板。

Lead 通过 ParliamentRequest 选择模块、覆盖参数，组装成 ParliamentConfig。
这里只提供“零件”和“参考装配”，不执行会议。
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from .parliament_schema import (
    ChamberConfig,
    MotionConfig,
    RoleConfig,
    SeatConfig,
    StageConfig,
    TrackConfig,
    UserAuthorityConfig,
    VetoConfig,
    VoteRule,
    VotingConfig,
)

# ---------------------------------------------------------------------------
# 席位模块
# ---------------------------------------------------------------------------

SEAT_MODULES: dict[str, SeatConfig] = {
    "all_members": SeatConfig(mode="all_members", total=None, notes="所有议员；适合大会轨道"),
    "fixed_9": SeatConfig(mode="fixed", total=9, notes="9 席小委员会"),
    "fixed_15": SeatConfig(mode="fixed", total=15, notes="15 席执行委员会"),
    "executive_15_5": SeatConfig(
        mode="permanent_plus_elected",
        total=15,
        permanent=5,
        elected=10,
        notes="15 席，5 常任 + 10 选举；参考安理会",
    ),
    "executive_5_2": SeatConfig(
        mode="permanent_plus_elected",
        total=5,
        permanent=2,
        elected=3,
        notes="5 席，2 常任 + 3 选举；用于小规模执行轨道验证",
    ),
    "executive_3_2": SeatConfig(
        mode="permanent_plus_elected",
        total=3,
        permanent=2,
        elected=1,
        notes="3 席，2 常任 + 1 选举；用于最小否决验证",
    ),
    "constitutional_3_2": SeatConfig(
        mode="permanent_plus_elected",
        total=3,
        permanent=2,
        elected=1,
        notes="3 席宪制会议：2 常任 + 1 选举；2/3 + 常任同意",
    ),
    "committee_9": SeatConfig(mode="fixed", total=9, notes="9 席工作委员会"),
}

# ---------------------------------------------------------------------------
# 角色模块
# ---------------------------------------------------------------------------

ROLE_MODULES: dict[str, RoleConfig] = {
    "member": RoleConfig(
        id="member",
        title="议员",
        kind="member",
        voting=True,
        duties=["阅读简报与文本", "发言、提案、修正、表决"],
    ),
    "speaker": RoleConfig(
        id="speaker",
        title="议长",
        kind="presiding",
        voting=False,
        neutrality=True,
        duties=["确认法定人数", "维持发言顺序", "裁定程序问题", "宣布表决结果"],
    ),
    "president": RoleConfig(
        id="president",
        title="主席",
        kind="presiding",
        voting=False,
        neutrality=True,
        duties=["主持会议", "裁定程序问题", "掌握时间与议程"],
    ),
    "clerk": RoleConfig(
        id="clerk",
        title="书记",
        kind="secretariat",
        voting=False,
        neutrality=True,
        duties=["登记文本与版本", "统计票数", "保存纪要"],
    ),
    "fact_checker": RoleConfig(
        id="fact_checker",
        title="事实核查员",
        kind="verification",
        voting=False,
        neutrality=True,
        duties=["核验事实与来源", "标记无依据主张"],
    ),
    "pen_holder": RoleConfig(
        id="pen_holder",
        title="执笔人",
        kind="drafting",
        voting=True,
        duties=["牵头起草文本", "吸收友好修正"],
    ),
    "chair": RoleConfig(
        id="chair",
        title="委员会主席",
        kind="presiding",
        voting=False,
        neutrality=True,
        duties=["主持委员会", "维持秩序", "宣布委员会结果"],
    ),
    "rapporteur": RoleConfig(
        id="rapporteur",
        title="报告员",
        kind="drafting",
        voting=False,
        duties=["汇总委员会意见", "向大会报告"],
    ),
    "permanent_member": RoleConfig(
        id="permanent_member",
        title="常任成员",
        kind="permanent",
        voting=True,
        duties=["参与执行轨道表决", "在实质事项上行使否决权"],
    ),
    "observer": RoleConfig(
        id="observer",
        title="观察员",
        kind="observer",
        voting=False,
        neutrality=True,
        duties=["受邀发言", "不参与表决"],
    ),
}

# ---------------------------------------------------------------------------
# 动议模块
# ---------------------------------------------------------------------------

MOTION_MODULES: dict[str, MotionConfig] = {
    "point_of_order": MotionConfig(
        id="point_of_order",
        label="程序问题",
        kind="procedural",
        precedence=100,
        description="立即裁决程序争议；不得借机讨论实质。",
    ),
    "suspend_meeting": MotionConfig(
        id="suspend_meeting",
        label="暂停会议",
        kind="procedural",
        precedence=90,
    ),
    "adjourn_meeting": MotionConfig(
        id="adjourn_meeting",
        label="休会",
        kind="procedural",
        precedence=80,
    ),
    "adjourn_debate": MotionConfig(
        id="adjourn_debate",
        label="暂停辩论",
        kind="procedural",
        precedence=70,
        debatable=True,
    ),
    "close_debate": MotionConfig(
        id="close_debate",
        label="终止辩论",
        kind="procedural",
        precedence=60,
        debatable=True,
    ),
    "refer_to_committee": MotionConfig(
        id="refer_to_committee",
        label="交付委员会",
        kind="procedural",
        precedence=50,
        debatable=True,
    ),
    "divide_proposal": MotionConfig(
        id="divide_proposal",
        label="分段表决",
        kind="procedural",
        precedence=40,
        debatable=True,
    ),
    "amend": MotionConfig(
        id="amend",
        label="修正",
        kind="substantive",
        vote_kind="substantive",
        precedence=30,
        debatable=True,
    ),
    "withdraw": MotionConfig(
        id="withdraw",
        label="撤回",
        kind="procedural",
        precedence=20,
    ),
    "reconsider": MotionConfig(
        id="reconsider",
        label="重新审议",
        kind="substantive",
        vote_kind="substantive",
        precedence=10,
        debatable=True,
    ),
    "request_information": MotionConfig(
        id="request_information",
        label="请求情报",
        kind="information",
        precedence=5,
        description="要求 Lead 补充数据或定义接口。",
    ),
    "recusal": MotionConfig(
        id="recusal",
        label="回避动议",
        kind="procedural",
        precedence=4,
        debatable=True,
    ),
    "veto": MotionConfig(
        id="veto",
        label="否决",
        kind="substantive",
        vote_kind="substantive",
        precedence=1,
        description="常任成员对实质事项明确反对，阻断决定。",
    ),
}


def _motions(ids: list[str]) -> list[MotionConfig]:
    return [deepcopy(MOTION_MODULES[motion_id]) for motion_id in ids]


# ---------------------------------------------------------------------------
# 阶段模块
# ---------------------------------------------------------------------------

STAGE_MODULES: dict[str, StageConfig] = {
    "call_to_order": StageConfig(
        id="call_to_order",
        label="开会",
        kind="call_to_order",
        allowed_motions=["point_of_order", "suspend_meeting", "adjourn_meeting"],
        timebox_minutes=5,
    ),
    "agenda": StageConfig(
        id="agenda",
        label="通过议程",
        kind="agenda",
        allowed_motions=["point_of_order", "suspend_meeting", "adjourn_meeting"],
        timebox_minutes=10,
    ),
    "general_debate": StageConfig(
        id="general_debate",
        label="一般性辩论",
        kind="debate",
        allowed_motions=["point_of_order", "suspend_meeting", "adjourn_debate", "close_debate", "request_information"],
        timebox_minutes=20,
    ),
    "committee_drafting": StageConfig(
        id="committee_drafting",
        label="委员会起草",
        kind="committee",
        allowed_motions=["point_of_order", "suspend_meeting", "adjourn_debate", "close_debate", "amend", "divide_proposal"],
        timebox_minutes=20,
    ),
    "committee_report": StageConfig(
        id="committee_report",
        label="委员会报告",
        kind="committee",
        allowed_motions=["point_of_order", "suspend_meeting", "adjourn_debate", "close_debate"],
        timebox_minutes=10,
    ),
    "plenary_debate": StageConfig(
        id="plenary_debate",
        label="全会辩论",
        kind="debate",
        allowed_motions=[
            "point_of_order",
            "suspend_meeting",
            "adjourn_debate",
            "close_debate",
            "amend",
            "divide_proposal",
            "request_information",
            "recusal",
        ],
        timebox_minutes=20,
    ),
    "amendment_vote": StageConfig(
        id="amendment_vote",
        label="修正案表决",
        kind="amendment",
        allowed_motions=["point_of_order", "divide_proposal", "withdraw"],
        timebox_minutes=10,
    ),
    "final_vote": StageConfig(
        id="final_vote",
        label="最终表决",
        kind="vote",
        allowed_motions=["point_of_order", "divide_proposal"],
        timebox_minutes=10,
    ),
    "executive_review": StageConfig(
        id="executive_review",
        label="执行审查",
        kind="review",
        allowed_motions=["point_of_order", "suspend_meeting", "close_debate", "amend", "veto", "request_information"],
        timebox_minutes=15,
    ),
    "deadlock": StageConfig(
        id="deadlock",
        label="僵局处理",
        kind="review",
        allowed_motions=["point_of_order", "suspend_meeting", "reconsider", "request_information"],
        timebox_minutes=10,
    ),
    "ratification": StageConfig(
        id="ratification",
        label="用户批准",
        kind="ratification",
        allowed_motions=["point_of_order"],
        timebox_minutes=30,
    ),
    "archive": StageConfig(
        id="archive",
        label="归档",
        kind="archive",
        timebox_minutes=5,
    ),
}


def _stages(ids: list[str]) -> list[StageConfig]:
    return [deepcopy(STAGE_MODULES[stage_id]) for stage_id in ids]


# ---------------------------------------------------------------------------
# 议事厅模块
# ---------------------------------------------------------------------------

MINIMAL_VOTING = VotingConfig(
    procedural=VoteRule(threshold="simple_majority"),
    substantive=VoteRule(threshold="simple_majority"),
)

ASSEMBLY_VOTING = VotingConfig(
    procedural=VoteRule(threshold="simple_majority"),
    substantive=VoteRule(threshold="simple_majority"),
    roll_call=True,
)

COMMITTEE_VOTING = VotingConfig(
    procedural=VoteRule(threshold="simple_majority"),
    substantive=VoteRule(threshold="simple_majority"),
)

EXECUTIVE_PROCEDURAL = VoteRule(
    threshold="custom",
    value=0.6,  # 9/15
    denominator="all_seats",
    tie="status_quo",
)
EXECUTIVE_SUBSTANTIVE = VoteRule(
    threshold="custom",
    value=0.6,
    denominator="all_seats",
    tie="status_quo",
    veto=VetoConfig(
        enabled=True,
        holders=["permanent_member"],
        scope="substantive_only",
        effect="block",
        review="assembly_debate",
    ),
)

CONSTITUTIONAL_VOTING = VotingConfig(
    procedural=VoteRule(threshold="two_thirds", denominator="all_seats", tie="status_quo"),
    substantive=VoteRule(
        threshold="two_thirds",
        denominator="all_seats",
        tie="status_quo",
        veto=VetoConfig(
            enabled=True,
            holders=["permanent_member"],
            scope="substantive_only",
            effect="block",
            review="user",
        ),
    ),
)

CHAMBER_MODULES: dict[str, ChamberConfig] = {
    "minimal_plenary": ChamberConfig(
        id="plenary",
        name="全体会议",
        kind="plenary",
        seats=deepcopy(SEAT_MODULES["all_members"]),
        roles=[deepcopy(ROLE_MODULES["speaker"]), deepcopy(ROLE_MODULES["member"]), deepcopy(ROLE_MODULES["clerk"])],
        voting=MINIMAL_VOTING,
        motions=_motions(
            [
                "point_of_order",
                "suspend_meeting",
                "adjourn_meeting",
                "adjourn_debate",
                "close_debate",
                "divide_proposal",
                "amend",
                "withdraw",
                "reconsider",
                "request_information",
                "recusal",
            ]
        ),
        stages=_stages(["call_to_order", "agenda", "general_debate", "plenary_debate", "amendment_vote", "final_vote", "archive"]),
        description="最小可用议会：一个全体会议，简单多数。",
    ),
    "assembly": ChamberConfig(
        id="assembly",
        name="大会",
        kind="plenary",
        seats=deepcopy(SEAT_MODULES["all_members"]),
        roles=[
            deepcopy(ROLE_MODULES["speaker"]),
            deepcopy(ROLE_MODULES["member"]),
            deepcopy(ROLE_MODULES["clerk"]),
            deepcopy(ROLE_MODULES["fact_checker"]),
        ],
        voting=ASSEMBLY_VOTING,
        motions=_motions(
            [
                "point_of_order",
                "suspend_meeting",
                "adjourn_meeting",
                "adjourn_debate",
                "close_debate",
                "refer_to_committee",
                "divide_proposal",
                "amend",
                "withdraw",
                "reconsider",
                "request_information",
                "recusal",
            ]
        ),
        stages=_stages(
            [
                "call_to_order",
                "agenda",
                "general_debate",
                "committee_report",
                "plenary_debate",
                "amendment_vote",
                "final_vote",
                "archive",
            ]
        ),
        description="大会轨道：全体议员、建议性、简单多数。",
    ),
    "committee_general": ChamberConfig(
        id="committee",
        name="工作委员会",
        kind="committee",
        seats=deepcopy(SEAT_MODULES["committee_9"]),
        roles=[
            deepcopy(ROLE_MODULES["chair"]),
            deepcopy(ROLE_MODULES["member"]),
            deepcopy(ROLE_MODULES["rapporteur"]),
            deepcopy(ROLE_MODULES["clerk"]),
        ],
        voting=COMMITTEE_VOTING,
        motions=_motions(
            [
                "point_of_order",
                "suspend_meeting",
                "adjourn_meeting",
                "adjourn_debate",
                "close_debate",
                "divide_proposal",
                "amend",
                "withdraw",
                "request_information",
            ]
        ),
        stages=_stages(["call_to_order", "agenda", "committee_drafting", "amendment_vote", "final_vote", "archive"]),
        description="委员会：起草、修订、形成报告。",
    ),
    "executive": ChamberConfig(
        id="executive",
        name="执行委员会",
        kind="executive",
        seats=deepcopy(SEAT_MODULES["executive_15_5"]),
        roles=[
            deepcopy(ROLE_MODULES["president"]),
            deepcopy(ROLE_MODULES["permanent_member"]).model_copy(update={"count": 5}),
            deepcopy(ROLE_MODULES["member"]).model_copy(update={"count": 10}),
            deepcopy(ROLE_MODULES["clerk"]),
        ],
        voting=VotingConfig(procedural=EXECUTIVE_PROCEDURAL, substantive=EXECUTIVE_SUBSTANTIVE),
        motions=_motions(
            [
                "point_of_order",
                "suspend_meeting",
                "adjourn_meeting",
                "close_debate",
                "divide_proposal",
                "amend",
                "reconsider",
                "veto",
                "request_information",
            ]
        ),
        stages=_stages(["call_to_order", "agenda", "executive_review", "final_vote", "deadlock", "archive"]),
        description="执行轨道：15 席、5 常任、9 票门槛、实质事项可否决。",
    ),
    "executive_simple": ChamberConfig(
        id="executive",
        name="执行委员会（5 席）",
        kind="executive",
        seats=deepcopy(SEAT_MODULES["executive_5_2"]),
        roles=[
            deepcopy(ROLE_MODULES["president"]),
            deepcopy(ROLE_MODULES["permanent_member"]).model_copy(update={"count": 2}),
            deepcopy(ROLE_MODULES["member"]).model_copy(update={"count": 3}),
            deepcopy(ROLE_MODULES["clerk"]),
        ],
        voting=VotingConfig(
            procedural=VoteRule(threshold="custom", value=0.6, denominator="all_seats", tie="status_quo"),
            substantive=VoteRule(
                threshold="custom",
                value=0.6,
                denominator="all_seats",
                tie="status_quo",
                veto=VetoConfig(
                    enabled=True,
                    holders=["permanent_member"],
                    scope="substantive_only",
                    effect="block",
                    review="assembly_debate",
                ),
            ),
        ),
        motions=_motions(
            [
                "point_of_order",
                "suspend_meeting",
                "adjourn_meeting",
                "close_debate",
                "divide_proposal",
                "amend",
                "reconsider",
                "request_information",
            ]
        ),
        stages=_stages(["call_to_order", "agenda", "plenary_debate", "amendment_vote", "final_vote", "archive"]),
        description="5 席执行委员会：2 常任 + 3 选举；3 票门槛；实质事项可否决。",
    ),
    "executive_micro": ChamberConfig(
        id="executive",
        name="执行委员会（3 席）",
        kind="executive",
        seats=deepcopy(SEAT_MODULES["executive_3_2"]),
        roles=[
            deepcopy(ROLE_MODULES["president"]),
            deepcopy(ROLE_MODULES["permanent_member"]).model_copy(update={"count": 2}),
            deepcopy(ROLE_MODULES["member"]),
            deepcopy(ROLE_MODULES["clerk"]),
        ],
        voting=VotingConfig(
            procedural=VoteRule(threshold="two_thirds", denominator="all_seats", tie="status_quo"),
            substantive=VoteRule(
                threshold="two_thirds",
                denominator="all_seats",
                tie="status_quo",
                veto=VetoConfig(
                    enabled=True,
                    holders=["permanent_member"],
                    scope="substantive_only",
                    effect="block",
                    review="assembly_debate",
                ),
            ),
        ),
        motions=_motions(
            [
                "point_of_order",
                "suspend_meeting",
                "adjourn_meeting",
                "close_debate",
                "divide_proposal",
                "amend",
                "reconsider",
                "request_information",
            ]
        ),
        stages=_stages(["call_to_order", "agenda", "plenary_debate", "amendment_vote", "final_vote", "archive"]),
        description="3 席执行委员会：2 常任 + 1 选举；2 票门槛；实质事项可否决。",
    ),
    "constitutional": ChamberConfig(
        id="constitutional",
        name="宪制会议",
        kind="constitutional",
        seats=deepcopy(SEAT_MODULES["all_members"]),
        roles=[
            deepcopy(ROLE_MODULES["president"]),
            deepcopy(ROLE_MODULES["permanent_member"]).model_copy(update={"count": 5}),
            deepcopy(ROLE_MODULES["member"]),
            deepcopy(ROLE_MODULES["clerk"]),
        ],
        voting=CONSTITUTIONAL_VOTING,
        motions=_motions(
            [
                "point_of_order",
                "suspend_meeting",
                "adjourn_meeting",
                "adjourn_debate",
                "close_debate",
                "divide_proposal",
                "amend",
                "withdraw",
                "reconsider",
                "request_information",
                "recusal",
            ]
        ),
        stages=_stages(
            [
                "call_to_order",
                "agenda",
                "plenary_debate",
                "amendment_vote",
                "final_vote",
                "ratification",
                "archive",
            ]
        ),
        description="宪制轨道：2/3 全体、常任同意、用户批准。",
    ),
    "constitutional_micro": ChamberConfig(
        id="constitutional",
        name="宪制会议（3 席）",
        kind="constitutional",
        seats=deepcopy(SEAT_MODULES["constitutional_3_2"]),
        roles=[
            deepcopy(ROLE_MODULES["president"]),
            deepcopy(ROLE_MODULES["permanent_member"]).model_copy(update={"count": 2}),
            deepcopy(ROLE_MODULES["member"]),
            deepcopy(ROLE_MODULES["clerk"]),
        ],
        voting=VotingConfig(
            procedural=VoteRule(threshold="two_thirds", denominator="all_seats", tie="status_quo"),
            substantive=VoteRule(
                threshold="two_thirds",
                denominator="all_seats",
                tie="status_quo",
                veto=VetoConfig(
                    enabled=True,
                    holders=["permanent_member"],
                    scope="substantive_only",
                    effect="block",
                    review="user",
                ),
            ),
        ),
        motions=_motions(
            [
                "point_of_order",
                "suspend_meeting",
                "adjourn_meeting",
                "adjourn_debate",
                "close_debate",
                "divide_proposal",
                "amend",
                "withdraw",
                "reconsider",
                "request_information",
                "recusal",
            ]
        ),
        stages=_stages(
            [
                "call_to_order",
                "agenda",
                "plenary_debate",
                "amendment_vote",
                "final_vote",
                "ratification",
                "archive",
            ]
        ),
        description="3 席宪制会议：2 常任 + 1 选举；2/3 + 常任同意 + 用户批准。",
    ),
    "standing_council": ChamberConfig(
        id="standing_council",
        name="常任理事会",
        kind="working_group",
        seats=deepcopy(SEAT_MODULES["fixed_9"]),
        roles=[
            deepcopy(ROLE_MODULES["president"]),
            deepcopy(ROLE_MODULES["member"]),
            deepcopy(ROLE_MODULES["clerk"]),
        ],
        voting=MINIMAL_VOTING,
        motions=_motions(
            [
                "point_of_order",
                "suspend_meeting",
                "adjourn_meeting",
                "adjourn_debate",
                "close_debate",
                "divide_proposal",
                "amend",
                "withdraw",
                "request_information",
                "recusal",
            ]
        ),
        stages=_stages(["call_to_order", "agenda", "general_debate", "plenary_debate", "amendment_vote", "final_vote", "archive"]),
        description="常任理事会：小规模常设机构，处理日常议程与紧急事务。",
    ),
}

# 执行轨道按 9/15 设置法定人数；宪制会议按 2/3；其他按简单多数。
for _chamber in CHAMBER_MODULES.values():
    if _chamber.kind == "executive":
        _chamber.quorum = 0.6
    elif _chamber.kind == "constitutional":
        _chamber.quorum = 2 / 3
    else:
        _chamber.quorum = 0.5

# 某些执行阶段引用的通用程序动议，在精简模块里补齐，避免 validate 警告。
for _chamber in CHAMBER_MODULES.values():
    if _chamber.kind != "executive":
        continue
    _existing = {motion.id for motion in _chamber.motions}
    for _motion_id in ("adjourn_debate", "withdraw", "recusal"):
        if _motion_id not in _existing:
            _chamber.motions.append(deepcopy(MOTION_MODULES[_motion_id]))

# ---------------------------------------------------------------------------
# 轨道模块
# ---------------------------------------------------------------------------

TRACK_MODULES: dict[str, TrackConfig] = {
    "minimal_track": TrackConfig(
        id="minimal",
        label="最小议程",
        agenda_types=["open", "decision", "emergency"],
        chambers=["plenary"],
        user_approval=True,
        description="开放/普通/紧急议程走全体会议；元议程请使用带宪制会议的模板。",
    ),
    "assembly_track": TrackConfig(
        id="assembly",
        label="大会轨道",
        agenda_types=["open", "decision"],
        chambers=["assembly"],
        user_approval=True,
        description="开放/普通决策；大会建议，用户批准。",
    ),
    "minimal_meta_track": TrackConfig(
        id="minimal_meta",
        label="最小元议程",
        agenda_types=["meta"],
        chambers=["plenary"],
        user_approval=True,
        description="最小议会讨论自身结构；结果必须经用户批准，不能自动生效。",
    ),
    "committee_track": TrackConfig(
        id="committee",
        label="委员会 + 大会",
        agenda_types=["open", "decision"],
        chambers=["committee", "assembly"],
        user_approval=True,
        description="先委员会起草，再大会表决。",
    ),
    "executive_track": TrackConfig(
        id="executive",
        label="执行轨道",
        agenda_types=["emergency"],
        chambers=["executive", "assembly"],
        user_approval=True,
        description="执行委员会先议，必要时交大会确认；用户批准。",
    ),
    "executive_simple_track": TrackConfig(
        id="executive_simple",
        label="执行轨道（单厅验证）",
        agenda_types=["emergency"],
        chambers=["executive"],
        user_approval=True,
        description="5 席执行委员会单独开会；用于验证否决与执行表决。",
    ),
    "executive_micro_track": TrackConfig(
        id="executive_micro",
        label="执行轨道（3 席否决验证）",
        agenda_types=["emergency"],
        chambers=["executive"],
        user_approval=True,
        description="3 席执行委员会单独开会；用于最小否决验证。",
    ),
    "executive_micro_to_assembly": TrackConfig(
        id="executive_micro_to_assembly",
        label="执行委员会 → 大会",
        agenda_types=["emergency"],
        chambers=["executive", "assembly"],
        user_approval=True,
        description="先由 3 席执行委员会表决，再交大会确认/审议；用户最终批准。",
    ),
    "assembly_to_constitutional_micro": TrackConfig(
        id="assembly_to_constitutional_micro",
        label="大会 → 宪制会议（3 席）",
        agenda_types=["meta"],
        chambers=["assembly", "constitutional"],
        user_approval=True,
        description="大会先议，再交 3 席宪制会议；2/3 + 常任同意 + 用户批准。",
    ),
    "constitutional_track": TrackConfig(
        id="constitutional",
        label="宪制轨道",
        agenda_types=["meta"],
        chambers=["assembly", "constitutional"],
        user_approval=True,
        description="大会辩论后交宪制会议；2/3 + 常任同意 + 用户批准。",
    ),
}

# ---------------------------------------------------------------------------
# 预置模板
# ---------------------------------------------------------------------------

PRESETS: dict[str, dict[str, Any]] = {
    "minimal": {
        "description": "最基础的单一议会：一个全体会议、简单多数、最小动议集。",
        "chambers": ["minimal_plenary"],
        "tracks": ["minimal_track"],
    },
    "minimal_meta": {
        "description": "最小议会的元议程：讨论自身结构；结果必须经用户批准。",
        "chambers": ["minimal_plenary"],
        "tracks": ["minimal_meta_track"],
    },
    "committee": {
        "description": "委员会 + 大会：适合需要起草与修订的普通议案。",
        "chambers": ["assembly", "committee_general"],
        "tracks": ["committee_track"],
    },
    "un_like": {
        "description": "联合国式双轨：大会 + 执行委员会 + 宪制会议；执行轨道带否决。",
        "chambers": ["assembly", "executive", "constitutional"],
        "tracks": ["assembly_track", "executive_track", "constitutional_track"],
    },
    "executive": {
        "description": "5 席执行委员会：2 常任 + 3 选举，3 票门槛，实质事项可否决。",
        "chambers": ["executive_simple"],
        "tracks": ["executive_simple_track"],
    },
    "executive_micro": {
        "description": "3 席执行委员会：2 常任 + 1 选举，2 票门槛，实质事项可否决。",
        "chambers": ["executive_micro"],
        "tracks": ["executive_micro_track"],
    },
    "un_like_micro": {
        "description": "微型联合国式跨厅：3 席执行委员会 → 大会；用户最终批准。",
        "chambers": ["executive_micro", "assembly"],
        "tracks": ["executive_micro_to_assembly"],
    },
    "un_like_constitutional_micro": {
        "description": "微型宪制跨厅：大会 → 3 席宪制会议；2/3 + 常任同意 + 用户批准。",
        "chambers": ["assembly", "constitutional_micro"],
        "tracks": ["assembly_to_constitutional_micro"],
    },
}

DEFAULT_USER_AUTHORITY = UserAuthorityConfig()


def module_catalog() -> dict[str, list[str]]:
    return {
        "seats": sorted(SEAT_MODULES),
        "roles": sorted(ROLE_MODULES),
        "motions": sorted(MOTION_MODULES),
        "stages": sorted(STAGE_MODULES),
        "chambers": sorted(CHAMBER_MODULES),
        "tracks": sorted(TRACK_MODULES),
        "presets": sorted(PRESETS),
    }
