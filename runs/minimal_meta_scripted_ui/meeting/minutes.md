# 优化议会结构：是否增设事实核查员并约束结构变更？

> session: `minimal-meta-001` · parliament: `minimal-meta-001` · chamber: `plenary` · track: `minimal_meta` · phase: `completed`

当前最小议会由议长、书记和三名议员组成，简单多数、用户最终批准。本议题讨论：是否在议会中增设一名中立事实核查员，要求结构变更先出 diff、经用户批准，并保留旧配置以便回滚。

## 参与者

| 姓名 | 角色 | 表决权 | 中立 |
|---|---|---|---|
| 议长 | 议长 | — | ✓ |
| 书记 | 书记 | — | ✓ |
| 亚历山大·汉密尔顿 | 议员 | ✓ | — |
| 亚伯拉罕·林肯 | 议员 | ✓ | — |
| 纳尔逊·曼德拉 | 议员 | ✓ | — |

## 议程

- **议会结构优化**（meta）：是否为议会增设事实核查员，并建立结构变更的 diff、用户批准与回滚机制。

## 草案

### 议会结构优化草案（v1）

1. 试点结束前提交公开评估报告；未达门槛则自动退出；续办须重新表决。
2. 议会增设一名中立事实核查员，由书记处任命，不参与表决，只负责核查事实与标注证据缺口。
3. 任何涉及席位、门槛、角色或轨道的结构变更，须在实施前提供结构与 diff，并经用户批准。
4. 每次结构变更保留旧配置版本，支持回滚；变更记录写入纪要。

版本哈希：`2067c6237ab0`

## 时间线

| # | 事件 | 参与者 | 内容 |
|---|---|---|---|
| 1 | session_started | | topic=优化议会结构：是否增设事实核查员并约束结构变更？, track=minimal_meta |
| 2 | opened | | quorum_required=2 |
| 3 | stage_changed | | agenda |
| 4 | agenda_adopted | | items=['议会结构优化'] |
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
| 25 | vote_closed | | id=vote_3, target_type=amendment, target_id=amendment_1, target_version=0, target_hash=85c0e5fdb841, kind=substantive... |
| 26 | amendment_adopted | | amendment_id=amendment_1, draft_version=1, hash=2067c6237ab0 |
| 27 | stage_changed | | final_vote |
| 28 | vote_cast | hamilton | aye |
| 29 | vote_cast | lincoln | aye |
| 30 | vote_cast | mandela | aye |
| 31 | vote_closed | | id=vote_4, target_type=draft, target_id=draft-1, target_version=1, target_hash=2067c6237ab0, kind=substantive, rule=s... |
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
- 草案版本：v1（`2067c6237ab0`）
- 票数：赞成 3 / 反对 0 / 弃权 0
- 需要用户批准：是

## 用户决定

- 决定：**approve**
- 理由：UI demo test