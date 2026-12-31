# 新结构复会：确认事实核查员到位且不参与表决

> session: `minimal-meta-v2-001` · parliament: `minimal-meta-001` · chamber: `plenary` · track: `minimal_meta` · phase: `completed`

议会 v0.2 结构已获用户批准：全体会议角色中增设一名中立事实核查员（不投票）。本场为使用新配置的复会验证，确认事实核查员进入会场、只核查不表决，其余程序与 v0.1 一致（简单多数、用户最终批准）。

## 参与者

| 姓名 | 角色 | 表决权 | 中立 |
|---|---|---|---|
| 议长 | 议长 | — | ✓ |
| 书记 | 书记 | — | ✓ |
| 事实核查员 | 事实核查员 | — | ✓ |
| 亚历山大·汉密尔顿 | 议员 | ✓ | — |
| 亚伯拉罕·林肯 | 议员 | ✓ | — |
| 纳尔逊·曼德拉 | 议员 | ✓ | — |

## 议程

- **复会验证**（meta）：确认 v0.2 结构生效：事实核查员存在且不参与表决。

## 草案

### 新结构复会确认草案（v1）

1. 试点结束前提交公开评估报告；未达门槛则自动退出；续办须重新表决。
2. 事实核查员对关键 claim 标注证据状态，其核查记录写入纪要。

版本哈希：`be3c8f5e1d1d`

## 时间线

| # | 事件 | 参与者 | 内容 |
|---|---|---|---|
| 1 | session_started | | topic=新结构复会：确认事实核查员到位且不参与表决, track=minimal_meta |
| 2 | opened | | quorum_required=2 |
| 3 | stage_changed | | agenda |
| 4 | agenda_adopted | | items=['复会验证'] |
| 5 | stage_changed | | general_debate |
| 6 | speech | hamilton | 我支持有期限、可评估的试点，并关注执行条件。|
| 7 | speech | lincoln | 我支持有期限、可评估的试点，并关注执行条件。|
| 8 | speech | mandela | 我支持有期限、可评估的试点，并关注执行条件。|
| 9 | motion_moved | hamilton | id=motion_1, type=close_debate, actor_id=hamilton, target_id=None, text=, status=proposed |
| 10 | vote_cast | hamilton | aye |
| 11 | vote_cast | lincoln | aye |
| 12 | vote_cast | mandela | aye |
| 13 | vote_closed | | id=vote_1, target_type=motion, target_id=motion_1, target_version=None, target_hash=, kind=procedural, rule=simple_ma... |
| 14 | stage_changed | | plenary_debate |
| 15 | amendment_proposed | hamilton | 试点结束前提交公开评估报告；未达门槛则自动退出；续办须重新表决。|
| 16 | motion_moved | hamilton | id=motion_2, type=close_debate, actor_id=hamilton, target_id=None, text=, status=proposed |
| 17 | vote_cast | hamilton | aye |
| 18 | vote_cast | lincoln | aye |
| 19 | vote_cast | mandela | aye |
| 20 | vote_closed | | id=vote_2, target_type=motion, target_id=motion_2, target_version=None, target_hash=, kind=procedural, rule=simple_ma... |
| 21 | stage_changed | | amendment_vote |
| 22 | vote_cast | hamilton | aye |
| 23 | vote_cast | lincoln | aye |
| 24 | vote_cast | mandela | aye |
| 25 | vote_closed | | id=vote_3, target_type=amendment, target_id=amendment_1, target_version=0, target_hash=357c1d416d9c, kind=substantive... |
| 26 | amendment_adopted | | amendment_id=amendment_1, draft_version=1, hash=be3c8f5e1d1d |
| 27 | stage_changed | | final_vote |
| 28 | vote_cast | hamilton | aye |
| 29 | vote_cast | lincoln | aye |
| 30 | vote_cast | mandela | aye |
| 31 | vote_closed | | id=vote_4, target_type=draft, target_id=draft-1, target_version=1, target_hash=be3c8f5e1d1d, kind=substantive, rule=s... |
| 32 | awaiting_user | | pending_user |
| 33 | user_decision | | approve |

## 表决

| id | 对象 | 规则 | 赞成 | 反对 | 弃权 | 法定人数 | 否决 | 结果 |
|---|---|---|---:|---:|---:|---|---|---|
| vote_1 | motion:motion_1 | simple_majority/present_and_voting | 3 | 0 | 0 | ✓ | — | 通过 |
| vote_2 | motion:motion_2 | simple_majority/present_and_voting | 3 | 0 | 0 | ✓ | — | 通过 |
| vote_3 | amendment:amendment_1 | simple_majority/present_and_voting | 3 | 0 | 0 | ✓ | — | 通过 |
| vote_4 | draft:draft-1 | simple_majority/present_and_voting | 3 | 0 | 0 | ✓ | — | 通过 |

## 修正案

| id | 条款 | 操作 | 结果 |
|---|---|---|---|
| amendment_1 | 1 | replace | adopted |

## 结果

- 结果：**adopted**
- 草案版本：v1（`be3c8f5e1d1d`）
- 票数：赞成 3 / 反对 0 / 弃权 0
- 需要用户批准：是

## 用户决定

- 决定：**approve**
- 理由：用户在 Council 面板作出决定