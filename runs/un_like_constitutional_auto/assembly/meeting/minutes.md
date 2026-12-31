# 是否将议会表决记录与修正案文本在 7 日内公开？

> session: `un-like-constitutional-micro-001-assembly` · parliament: `un-like-constitutional-micro-001` · chamber: `assembly` · track: `assembly_to_constitutional_micro` · phase: `awaiting_user`

议会改革的一部分：公众要求提高透明度。大会先审议公开时限与例外，再交宪制会议按 2/3 门槛和常任同意作最终决定。

## 参与者

| 姓名 | 角色 | 表决权 | 中立 |
|---|---|---|---|
| 议长 | 议长 | — | ✓ |
| 书记 | 书记 | — | ✓ |
| 亚历山大·汉密尔顿 | 议员 | ✓ | — |
| 亚伯拉罕·林肯 | 议员 | ✓ | — |
| 纳尔逊·曼德拉 | 议员 | ✓ | — |

## 议程

- **表决记录公开规则**（meta）：是否要求全体会议表决记录与修正案文本在 7 日内公开，并规定例外。

## 草案

### 表决记录公开规则草案（v1）

1. 全体会议的表决记录与修正案文本应在会议结束后 7 日内公开。
2. 涉及个人隐私、国家安全或未决调查的内容可作有限遮蔽，但须说明理由。
3. 公开文本应便于检索，并保留至少 10 年。
4. 由书记处负责公开，并每半年向议会报告执行情况；报告须列明未在 7 日内公开的条目、遮蔽的条目及各自理由，议会得就任一遮蔽决定要求复核。

版本哈希：`6e4797002d92`

## 时间线

| # | 事件 | 参与者 | 内容 |
|---|---|---|---|
| 1 | session_started | | topic=是否将议会表决记录与修正案文本在 7 日内公开？, track=assembly_to_constitutional_micro |
| 2 | opened | | quorum_required=2 |
| 3 | stage_changed | | agenda |
| 4 | agenda_adopted | | items=['表决记录公开规则'] |
| 5 | stage_changed | | general_debate |
| 6 | speech | hamilton | 议长先生，我支持这部草案。公开表决记录与修正案文本，是让选民看清谁承担成本、谁获得收益的最低成本手段；它约束派系，也增强议会的信用。但我要提醒两处：其一，七日期限须以书记处具备人手为前提，否则规则沦为纸面承诺；其二，遮蔽条款必须窄，且... |
| 7 | speech | lincoln | 议长先生，我支持这部草案。人民有权知道他们的代表如何投票、文本如何被修改；秘密滋生猜疑，而猜疑正是分裂的温床。但我请诸位注意两点：其一，遮蔽条款须窄而可复核，否则它将成为掩盖的借口，而非保护；其二，七日期限若无书记处人手支撑，规则便只... |
| 8 | speech | mandela | 议长先生，我支持这部草案。我在狱中度过二十七年，深知秘密如何滋养恐惧，而恐惧又滋养压迫。人民有权看见他们的代表如何投票、文本如何被修改——这不是对议会的攻击，而是对它的信任投票。但请听我一句：公开若只服务于羞辱与清算，它便成了复仇的另... |
| 9 | motion_moved | hamilton | id=motion_1, type=close_debate, actor_id=hamilton, target_id=None, text=, status=proposed |
| 10 | vote_cast | hamilton | aye |
| 11 | vote_cast | lincoln | aye |
| 12 | vote_cast | mandela | nay |
| 13 | vote_closed | | id=vote_1, target_type=motion, target_id=motion_1, target_version=None, target_hash=, kind=procedural, rule=simple_ma... |
| 14 | stage_changed | | plenary_debate |
| 15 | amendment_proposed | hamilton | 由书记处负责公开，并每半年向议会报告执行情况；报告须列明未在 7 日内公开的条目、遮蔽的条目及各自理由，议会得就任一遮蔽决定要求复核。|
| 16 | motion_moved | hamilton | id=motion_2, type=close_debate, actor_id=hamilton, target_id=None, text=, status=proposed |
| 17 | vote_cast | hamilton | aye |
| 18 | vote_cast | lincoln | aye |
| 19 | vote_cast | mandela | aye |
| 20 | vote_closed | | id=vote_2, target_type=motion, target_id=motion_2, target_version=None, target_hash=, kind=procedural, rule=simple_ma... |
| 21 | stage_changed | | amendment_vote |
| 22 | vote_cast | hamilton | aye |
| 23 | vote_cast | lincoln | aye |
| 24 | vote_cast | mandela | aye |
| 25 | vote_closed | | id=vote_3, target_type=amendment, target_id=amendment_1, target_version=0, target_hash=a7c2cae82fef, kind=substantive... |
| 26 | amendment_adopted | | amendment_id=amendment_1, draft_version=1, hash=6e4797002d92 |
| 27 | stage_changed | | final_vote |
| 28 | vote_cast | hamilton | aye |
| 29 | vote_cast | lincoln | aye |
| 30 | vote_cast | mandela | aye |
| 31 | vote_closed | | id=vote_4, target_type=draft, target_id=draft-1, target_version=1, target_hash=6e4797002d92, kind=substantive, rule=s... |
| 32 | awaiting_user | | pending_user |

## 表决

| id | 对象 | 规则 | 赞成 | 反对 | 弃权 | 法定人数 | 否决 | 结果 |
|---|---|---|---:|---:|---:|---|---|---|
| vote_1 | motion:motion_1 | simple_majority/present_and_voting | 2 | 1 | 0 | ✓ | — | 通过 |
| vote_2 | motion:motion_2 | simple_majority/present_and_voting | 3 | 0 | 0 | ✓ | — | 通过 |
| vote_3 | amendment:amendment_1 | simple_majority/present_and_voting | 3 | 0 | 0 | ✓ | — | 通过 |
| vote_4 | draft:draft-1 | simple_majority/present_and_voting | 3 | 0 | 0 | ✓ | — | 通过 |

## 修正案

| id | 条款 | 操作 | 结果 |
|---|---|---|---|
| amendment_1 | 4 | replace | adopted |

## 结果

- 结果：**pending_user**
- 草案版本：v1（`6e4797002d92`）
- 票数：赞成 3 / 反对 0 / 弃权 0
- 需要用户批准：是