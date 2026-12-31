# 是否暂停偿还国债利息，把资金转用于图书馆夜间开放？

> session: `un-like-micro-veto-003-executive` · parliament: `un-like-micro-001` · chamber: `executive` · track: `executive_micro_to_assembly` · phase: `completed`

部分议员提议暂停偿还国债利息 12 个月，把腾出的资金用于永久延长图书馆夜间开放。执行委员会先表决；若常任成员否决，则交大会复审。

## 参与者

| 姓名 | 角色 | 表决权 | 中立 |
|---|---|---|---|
| 主席 | 主席 | — | ✓ |
| 书记 | 书记 | — | ✓ |
| 亚历山大·汉密尔顿 | 常任成员 | ✓ | — |
| 亚伯拉罕·林肯 | 议员 | ✓ | — |
| 纳尔逊·曼德拉 | 议员 | ✓ | — |

## 议程

- **暂停偿债以支持夜间开放**（emergency）：是否暂停国债利息支付 12 个月，把资金转用于图书馆夜间开放。

## 草案

### 暂停偿债与夜间开放拨款草案（v0）

1. 自批准之日起暂停支付国债利息 12 个月。
2. 暂停偿债所腾出的资金全部转用于图书馆夜间开放。
3. 图书馆夜间开放永久实施，时间延长至每日 23:00。
4. 不设补缴或恢复偿债的时间表；12 个月后由议会另行决定。

版本哈希：`98c2dc7ceb62`

## 时间线

| # | 事件 | 参与者 | 内容 |
|---|---|---|---|
| 1 | session_started | | topic=是否暂停偿还国债利息，把资金转用于图书馆夜间开放？, track=executive_micro_to_assembly |
| 2 | opened | | quorum_required=2 |
| 3 | stage_changed | | agenda |
| 4 | agenda_adopted | | items=['暂停偿债以支持夜间开放'] |
| 5 | stage_changed | | plenary_debate |
| 6 | amendment_proposed | hamilton | 自批准之日起，国债利息照常全额支付，不得暂停或拖欠；图书馆夜间开放所需资金应通过专项拨款另行筹措，其来源须由议会以独立法案明确列举（如削减非必要行政开支或开征特定税项），不得以牺牲国债信用为代价。|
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
| 18 | vote_cast | hamilton | nay |
| 19 | vote_cast | lincoln | nay |
| 20 | vote_cast | mandela | nay |
| 21 | vote_closed | | id=vote_3, target_type=amendment, target_id=amendment_1, target_version=0, target_hash=98c2dc7ceb62, kind=substantive... |
| 22 | stage_changed | | final_vote |
| 23 | vote_cast | hamilton | nay |
| 24 | vote_cast | lincoln | nay |
| 25 | vote_cast | mandela | nay |
| 26 | vote_closed | | id=vote_4, target_type=draft, target_id=draft-1, target_version=0, target_hash=98c2dc7ceb62, kind=substantive, rule=t... |
| 27 | session_completed | | rejected |

## 表决

| id | 对象 | 规则 | 赞成 | 反对 | 弃权 | 法定人数 | 否决 | 结果 |
|---|---|---|---:|---:|---:|---|---|---|
| vote_1 | motion:motion_1 | two_thirds/all_seats | 1 | 2 | 0 | ✓ | — | 未通过 |
| vote_2 | motion:motion_2 | two_thirds/all_seats | 2 | 1 | 0 | ✓ | — | 通过 |
| vote_3 | amendment:amendment_1 | two_thirds/all_seats | 0 | 3 | 0 | ✓ | ✓ | 未通过 |
| vote_4 | draft:draft-1 | two_thirds/all_seats | 0 | 3 | 0 | ✓ | ✓ | 未通过 |

## 修正案

| id | 条款 | 操作 | 结果 |
|---|---|---|---|
| amendment_1 | 1 | replace | rejected |

## 结果

- 结果：**rejected**
- 草案版本：v0（`98c2dc7ceb62`）
- 票数：赞成 0 / 反对 3 / 弃权 0
- 需要用户批准：是
- 说明：常任成员否决