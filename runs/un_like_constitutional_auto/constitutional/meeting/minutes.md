# 是否将议会表决记录与修正案文本在 7 日内公开？

> session: `un-like-constitutional-micro-001-constitutional` · parliament: `un-like-constitutional-micro-001` · chamber: `constitutional` · track: `assembly_to_constitutional_micro` · phase: `awaiting_user`

议会改革的一部分：公众要求提高透明度。大会先审议公开时限与例外，再交宪制会议按 2/3 门槛和常任同意作最终决定。

## 参与者

| 姓名 | 角色 | 表决权 | 中立 |
|---|---|---|---|
| 主席 | 主席 | — | ✓ |
| 书记 | 书记 | — | ✓ |
| 亚历山大·汉密尔顿 | 常任成员 | ✓ | — |
| 亚伯拉罕·林肯 | 常任成员 | ✓ | — |
| 纳尔逊·曼德拉 | 议员 | ✓ | — |

## 议程

- **表决记录公开规则**（meta）：是否要求全体会议表决记录与修正案文本在 7 日内公开，并规定例外。

## 草案

### 表决记录公开规则草案（v2）

1. 全体会议的表决记录与修正案文本应在会议结束后 7 日内公开。
2. 涉及个人隐私、国家安全或未决调查的内容可作有限遮蔽，但须说明理由。
3. 公开文本应便于检索，并保留至少 10 年。
4. 由书记处负责公开，并每半年向议会报告执行情况；报告须列明未在 7 日内公开的条目、遮蔽的条目及各自理由，议会得就任一遮蔽决定要求复核。复核由议会指定的常设委员会受理，须在收到请求后 14 日内作出裁定；裁定与理由一并记入公开文本。

版本哈希：`05933e7a7736`

## 时间线

| # | 事件 | 参与者 | 内容 |
|---|---|---|---|
| 1 | session_started | | topic=是否将议会表决记录与修正案文本在 7 日内公开？, track=assembly_to_constitutional_micro |
| 2 | opened | | quorum_required=2 |
| 3 | stage_changed | | agenda |
| 4 | agenda_adopted | | items=['表决记录公开规则'] |
| 5 | stage_changed | | plenary_debate |
| 6 | amendment_proposed | hamilton | 由书记处负责公开，并每半年向议会报告执行情况；报告须列明未在 7 日内公开的条目、遮蔽的条目及各自理由，议会得就任一遮蔽决定要求复核。复核由议会指定的常设委员会受理，须在收到请求后 14 日内作出裁定；裁定与理由一并记入公开文本。|
| 7 | motion_moved | hamilton | id=motion_1, type=close_debate, actor_id=hamilton, target_id=None, text=, status=proposed |
| 8 | vote_cast | hamilton | aye |
| 9 | vote_cast | lincoln | nay |
| 10 | vote_cast | mandela | nay |
| 11 | vote_closed | | id=vote_1, target_type=motion, target_id=motion_1, target_version=None, target_hash=, kind=procedural, rule=two_third... |
| 12 | motion_moved | lincoln | id=motion_2, type=close_debate, actor_id=lincoln, target_id=None, text=, status=proposed |
| 13 | vote_cast | hamilton | aye |
| 14 | vote_cast | lincoln | aye |
| 15 | vote_cast | mandela | nay |
| 16 | vote_closed | | id=vote_2, target_type=motion, target_id=motion_2, target_version=None, target_hash=, kind=procedural, rule=two_third... |
| 17 | stage_changed | | amendment_vote |
| 18 | vote_cast | hamilton | aye |
| 19 | vote_cast | lincoln | aye |
| 20 | vote_cast | mandela | aye |
| 21 | vote_closed | | id=vote_3, target_type=amendment, target_id=amendment_1, target_version=1, target_hash=6e4797002d92, kind=substantive... |
| 22 | amendment_adopted | | amendment_id=amendment_1, draft_version=2, hash=05933e7a7736 |
| 23 | stage_changed | | final_vote |
| 24 | vote_cast | hamilton | aye |
| 25 | vote_cast | lincoln | aye |
| 26 | vote_cast | mandela | aye |
| 27 | vote_closed | | id=vote_4, target_type=draft, target_id=draft-1, target_version=2, target_hash=05933e7a7736, kind=substantive, rule=t... |
| 28 | awaiting_user | | pending_user |

## 表决

| id | 对象 | 规则 | 赞成 | 反对 | 弃权 | 法定人数 | 否决 | 结果 |
|---|---|---|---:|---:|---:|---|---|---|
| vote_1 | motion:motion_1 | two_thirds/all_seats | 1 | 2 | 0 | ✓ | — | 未通过 |
| vote_2 | motion:motion_2 | two_thirds/all_seats | 2 | 1 | 0 | ✓ | — | 通过 |
| vote_3 | amendment:amendment_1 | two_thirds/all_seats | 3 | 0 | 0 | ✓ | — | 通过 |
| vote_4 | draft:draft-1 | two_thirds/all_seats | 3 | 0 | 0 | ✓ | — | 通过 |

## 修正案

| id | 条款 | 操作 | 结果 |
|---|---|---|---|
| amendment_1 | 4 | replace | adopted |

## 结果

- 结果：**pending_user**
- 草案版本：v2（`05933e7a7736`）
- 票数：赞成 3 / 反对 0 / 弃权 0
- 需要用户批准：是