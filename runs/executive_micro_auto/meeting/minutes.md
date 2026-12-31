# 是否批准向冲突地区部署维和部队？

> session: `executive-micro-001` · parliament: `executive-micro-001` · chamber: `executive` · track: `executive_micro` · phase: `completed`

某地区停火协议脆弱，平民伤亡上升。执行委员会需决定是否授权部署一支维和部队，期限 12 个月；预算与撤出条件尚需明确。

## 参与者

| 姓名 | 角色 | 表决权 | 中立 |
|---|---|---|---|
| 主席 | 主席 | — | ✓ |
| 书记 | 书记 | — | ✓ |
| 亚历山大·汉密尔顿 | 常任成员 | ✓ | — |
| 亚伯拉罕·林肯 | 常任成员 | ✓ | — |
| 纳尔逊·曼德拉 | 议员 | ✓ | — |

## 议程

- **维和部署授权**（emergency）：是否授权部署维和部队，并设定期限、预算与撤出条件。

## 草案

### 维和部署授权草案（v0）

1. 授权部署一支维和部队，期限 12 个月。
2. 兵力规模以保护平民与监测停火为限。
3. 预算由成员国自愿捐款与分摊相结合。
4. 每 6 个月提交评估报告，条件变化时提前复审。

版本哈希：`4a53219aa7fc`

## 时间线

| # | 事件 | 参与者 | 内容 |
|---|---|---|---|
| 1 | session_started | | topic=是否批准向冲突地区部署维和部队？, track=executive_micro |
| 2 | opened | | quorum_required=2 |
| 3 | stage_changed | | agenda |
| 4 | agenda_adopted | | items=['维和部署授权'] |
| 5 | stage_changed | | plenary_debate |
| 6 | amendment_proposed | hamilton | 预算由成员国按既定分摊比例承担主要部分，自愿捐款仅作补充；任何自愿捐款不得附带指挥权、部署条件或政策让步；授权拨款须先经议会核准，未获拨款不得启动部署。|
| 7 | motion_moved | hamilton | id=motion_1, type=close_debate, actor_id=hamilton, target_id=None, text=, status=proposed |
| 8 | vote_cast | hamilton | aye |
| 9 | vote_cast | lincoln | nay |
| 10 | vote_cast | mandela | nay |
| 11 | vote_closed | | id=vote_1, target_type=motion, target_id=motion_1, target_version=None, target_hash=, kind=procedural, rule=custom, d... |
| 12 | motion_moved | lincoln | id=motion_2, type=close_debate, actor_id=lincoln, target_id=None, text=, status=proposed |
| 13 | vote_cast | hamilton | aye |
| 14 | vote_cast | lincoln | aye |
| 15 | vote_cast | mandela | nay |
| 16 | vote_closed | | id=vote_2, target_type=motion, target_id=motion_2, target_version=None, target_hash=, kind=procedural, rule=custom, d... |
| 17 | motion_moved | mandela | id=motion_3, type=close_debate, actor_id=mandela, target_id=None, text=, status=proposed |
| 18 | vote_cast | hamilton | aye |
| 19 | vote_cast | lincoln | nay |
| 20 | vote_cast | mandela | aye |
| 21 | vote_closed | | id=vote_3, target_type=motion, target_id=motion_3, target_version=None, target_hash=, kind=procedural, rule=custom, d... |
| 22 | motion_moved | hamilton | id=motion_4, type=suspend_meeting, actor_id=hamilton, target_id=None, text=, status=proposed |
| 23 | vote_cast | hamilton | aye |
| 24 | vote_cast | lincoln | aye |
| 25 | vote_cast | mandela | nay |
| 26 | vote_closed | | id=vote_4, target_type=motion, target_id=motion_4, target_version=None, target_hash=, kind=procedural, rule=custom, d... |
| 27 | motion_moved | lincoln | id=motion_5, type=suspend_meeting, actor_id=lincoln, target_id=None, text=, status=proposed |
| 28 | vote_cast | hamilton | nay |
| 29 | vote_cast | lincoln | aye |
| 30 | vote_cast | mandela | nay |
| 31 | vote_closed | | id=vote_5, target_type=motion, target_id=motion_5, target_version=None, target_hash=, kind=procedural, rule=custom, d... |
| 32 | motion_moved | mandela | id=motion_6, type=suspend_meeting, actor_id=mandela, target_id=None, text=, status=proposed |
| 33 | vote_cast | hamilton | aye |
| 34 | vote_cast | lincoln | aye |
| 35 | vote_cast | mandela | aye |
| 36 | vote_closed | | id=vote_6, target_type=motion, target_id=motion_6, target_version=None, target_hash=, kind=procedural, rule=custom, d... |
| 37 | session_completed | | rejected |

## 表决

| id | 对象 | 规则 | 赞成 | 反对 | 弃权 | 法定人数 | 否决 | 结果 |
|---|---|---|---:|---:|---:|---|---|---|
| vote_1 | motion:motion_1 | custom/all_seats | 1 | 2 | 0 | ✓ | — | 未通过 |
| vote_2 | motion:motion_2 | custom/all_seats | 2 | 1 | 0 | ✓ | — | 未通过 |
| vote_3 | motion:motion_3 | custom/all_seats | 2 | 1 | 0 | ✓ | — | 未通过 |
| vote_4 | motion:motion_4 | custom/all_seats | 2 | 1 | 0 | ✓ | — | 未通过 |
| vote_5 | motion:motion_5 | custom/all_seats | 1 | 2 | 0 | ✓ | — | 未通过 |
| vote_6 | motion:motion_6 | custom/all_seats | 3 | 0 | 0 | ✓ | — | 通过 |

## 修正案

| id | 条款 | 操作 | 结果 |
|---|---|---|---|
| amendment_1 | 3 | replace | proposed |

## 结果

- 结果：**rejected**
- 草案版本：v0（`4a53219aa7fc`）
- 票数：赞成 0 / 反对 0 / 弃权 0
- 需要用户批准：否
- 说明：会议因 suspend_meeting 结束