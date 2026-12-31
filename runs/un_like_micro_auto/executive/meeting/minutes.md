# 是否批准向地震灾区派遣工程与医疗救援队？

> session: `un-like-micro-001-executive` · parliament: `un-like-micro-001` · chamber: `executive` · track: `executive_micro_to_assembly` · phase: `awaiting_user`

邻国发生强震，基础设施严重受损，灾区请求国际救援。执行委员会先决定是否授权派遣工程与医疗救援队，期限 3 个月；随后交大会确认与审议。

## 参与者

| 姓名 | 角色 | 表决权 | 中立 |
|---|---|---|---|
| 主席 | 主席 | — | ✓ |
| 书记 | 书记 | — | ✓ |
| 亚历山大·汉密尔顿 | 常任成员 | ✓ | — |
| 亚伯拉罕·林肯 | 常任成员 | ✓ | — |
| 纳尔逊·曼德拉 | 议员 | ✓ | — |

## 议程

- **灾区救援授权**（emergency）：是否授权派遣工程与医疗救援队，并设定期限、预算与撤出条件。

## 草案

### 灾区救援授权草案（v1）

1. 授权派遣一支工程与医疗救援队，期限 3 个月。
2. 任务以搜救、临时医疗与基础设施抢通为限。
3. 预算由现有应急基金列支，单列账目并公开；若应急基金不足，授权财政部长在向议会报告后，以不超过本次拨款总额的额度临时垫付，事后须经议会追认。
4. 每 30 天提交评估报告，安全条件恶化时提前撤出。

版本哈希：`49bba25dcd85`

## 时间线

| # | 事件 | 参与者 | 内容 |
|---|---|---|---|
| 1 | session_started | | topic=是否批准向地震灾区派遣工程与医疗救援队？, track=executive_micro_to_assembly |
| 2 | opened | | quorum_required=2 |
| 3 | stage_changed | | agenda |
| 4 | agenda_adopted | | items=['灾区救援授权'] |
| 5 | stage_changed | | plenary_debate |
| 6 | amendment_proposed | hamilton | 预算由现有应急基金列支，单列账目并公开；若应急基金不足，授权财政部长在向议会报告后，以不超过本次拨款总额的额度临时垫付，事后须经议会追认。|
| 7 | motion_moved | hamilton | id=motion_1, type=close_debate, actor_id=hamilton, target_id=None, text=, status=proposed |
| 8 | vote_cast | hamilton | aye |
| 9 | vote_cast | lincoln | nay |
| 10 | vote_cast | mandela | nay |
| 11 | vote_closed | | id=vote_1, target_type=motion, target_id=motion_1, target_version=None, target_hash=, kind=procedural, rule=custom, d... |
| 12 | motion_moved | lincoln | id=motion_2, type=close_debate, actor_id=lincoln, target_id=None, text=, status=proposed |
| 13 | vote_cast | hamilton | aye |
| 14 | vote_cast | lincoln | aye |
| 15 | vote_cast | mandela | aye |
| 16 | vote_closed | | id=vote_2, target_type=motion, target_id=motion_2, target_version=None, target_hash=, kind=procedural, rule=custom, d... |
| 17 | stage_changed | | amendment_vote |
| 18 | vote_cast | hamilton | aye |
| 19 | vote_cast | lincoln | aye |
| 20 | vote_cast | mandela | aye |
| 21 | vote_closed | | id=vote_3, target_type=amendment, target_id=amendment_1, target_version=0, target_hash=ad81bdb70e9c, kind=substantive... |
| 22 | amendment_adopted | | amendment_id=amendment_1, draft_version=1, hash=49bba25dcd85 |
| 23 | stage_changed | | final_vote |
| 24 | vote_cast | hamilton | aye |
| 25 | vote_cast | lincoln | aye |
| 26 | vote_cast | mandela | aye |
| 27 | vote_closed | | id=vote_4, target_type=draft, target_id=draft-1, target_version=1, target_hash=49bba25dcd85, kind=substantive, rule=c... |
| 28 | awaiting_user | | pending_user |

## 表决

| id | 对象 | 规则 | 赞成 | 反对 | 弃权 | 法定人数 | 否决 | 结果 |
|---|---|---|---:|---:|---:|---|---|---|
| vote_1 | motion:motion_1 | custom/all_seats | 1 | 2 | 0 | ✓ | — | 未通过 |
| vote_2 | motion:motion_2 | custom/all_seats | 3 | 0 | 0 | ✓ | — | 通过 |
| vote_3 | amendment:amendment_1 | custom/all_seats | 3 | 0 | 0 | ✓ | — | 通过 |
| vote_4 | draft:draft-1 | custom/all_seats | 3 | 0 | 0 | ✓ | — | 通过 |

## 修正案

| id | 条款 | 操作 | 结果 |
|---|---|---|---|
| amendment_1 | 3 | replace | adopted |

## 结果

- 结果：**pending_user**
- 草案版本：v1（`49bba25dcd85`）
- 票数：赞成 3 / 反对 0 / 弃权 0
- 需要用户批准：是