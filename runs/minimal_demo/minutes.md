# 是否在社区图书馆增设夜间开放时段？

> session: `minimal-demo-001` · parliament: `minimal-001` · chamber: `plenary` · track: `minimal` · phase: `completed`

社区图书馆目前 18:00 闭馆，部分上班族与学生希望延长到 22:00。延长开放会增加人工、安保与能源成本，也可能影响周边居民。

## 参与者

| 姓名 | 角色 | 表决权 | 中立 |
|---|---|---|---|
| 议长 | 议长 | — | ✓ |
| 书记 | 书记 | — | ✓ |
| 议员 A（上班族代表） | 议员 | ✓ | — |
| 议员 B（财政保守派） | 议员 | ✓ | — |
| 议员 C（图书馆之友） | 议员 | ✓ | — |
| 议员 D（社区居民） | 议员 | ✓ | — |
| 议员 E（安保与成本） | 议员 | ✓ | — |

## 议程

- **夜间开放试点**（decision）：是否举行为期 6 个月的夜间开放试点，并设置评估与退出机制。

## 草案

### 社区图书馆夜间开放试点方案（v1）

1. 自批准之日起，举行为期 6 个月的夜间开放试点。
2. 试点期间每周一至周五延长开放至 21:30，周六延长至 20:00，周日维持原时间。
3. 增设夜间安保与值班人员，预算从图书馆年度结余中列支。
4. 试点结束前一个月提交评估报告，若使用率低于阈值则自动退出。

版本哈希：`9532ab26db2a`

## 时间线

| # | 事件 | 参与者 | 内容 |
|---|---|---|---|
| 1 | session_started | | topic=是否在社区图书馆增设夜间开放时段？, track=minimal |
| 2 | opened | | quorum_required=3 |
| 3 | stage_changed | | agenda |
| 4 | agenda_adopted | | items=['夜间开放试点'] |
| 5 | stage_changed | | general_debate |
| 6 | speech | alice | 我支持试点。很多上班族 18:00 才下班，夜间开放是实际需求，建议先做 6 个月试点。|
| 7 | speech | bob | 我担心成本。人工、安保、能源都要钱，预算从哪里来？如果没有退出机制，试点容易变成永久支出。|
| 8 | speech | carol | 图书馆的价值不只是借书，也是社区空间。可以用使用率、夜间借阅量和居民反馈来评估。|
| 9 | motion_moved | alice | id=motion_1, type=close_debate, actor_id=alice, target_id=None, text=, status=proposed |
| 10 | vote_cast | alice | aye |
| 11 | vote_cast | bob | nay |
| 12 | vote_cast | carol | aye |
| 13 | vote_cast | dave | aye |
| 14 | vote_cast | eve | nay |
| 15 | vote_closed | | id=vote_1, target_type=motion, target_id=motion_1, target_version=None, target_hash=, kind=procedural, rule=simple_ma... |
| 16 | stage_changed | | plenary_debate |
| 17 | speech | dave | 我支持试点，但希望周末也至少开放一天，否则上班族还是用不上。|
| 18 | speech | eve | 如果延长到 21:30，安保必须同步延长；我建议把安保成本写进条款。|
| 19 | amendment_proposed | dave | 试点期间每周一至周五延长开放至 21:30，周六延长至 20:00，周日维持原时间。|
| 20 | motion_moved | carol | id=motion_2, type=close_debate, actor_id=carol, target_id=None, text=, status=proposed |
| 21 | vote_cast | alice | aye |
| 22 | vote_cast | bob | aye |
| 23 | vote_cast | carol | aye |
| 24 | vote_cast | dave | nay |
| 25 | vote_cast | eve | nay |
| 26 | vote_closed | | id=vote_2, target_type=motion, target_id=motion_2, target_version=None, target_hash=, kind=procedural, rule=simple_ma... |
| 27 | stage_changed | | amendment_vote |
| 28 | vote_cast | alice | aye |
| 29 | vote_cast | bob | nay |
| 30 | vote_cast | carol | aye |
| 31 | vote_cast | dave | aye |
| 32 | vote_cast | eve | nay |
| 33 | vote_closed | | id=vote_3, target_type=amendment, target_id=amendment_1, target_version=0, target_hash=401bbd236e37, kind=substantive... |
| 34 | amendment_adopted | | amendment_id=amendment_1, draft_version=1, hash=9532ab26db2a |
| 35 | stage_changed | | final_vote |
| 36 | vote_cast | alice | aye |
| 37 | vote_cast | bob | nay |
| 38 | vote_cast | carol | aye |
| 39 | vote_cast | dave | aye |
| 40 | vote_cast | eve | nay |
| 41 | vote_closed | | id=vote_4, target_type=draft, target_id=draft-1, target_version=1, target_hash=9532ab26db2a, kind=substantive, rule=s... |
| 42 | awaiting_user | | pending_user |
| 43 | user_decision | | approve |
| 44 | stage_changed | | archive |
| 45 | archived | | adopted |

## 表决

| id | 对象 | 规则 | 赞成 | 反对 | 弃权 | 法定人数 | 否决 | 结果 |
|---|---|---|---:|---:|---:|---|---|---|
| vote_1 | motion:motion_1 | simple_majority/present_and_voting | 3 | 2 | 0 | ✓ | — | 通过 |
| vote_2 | motion:motion_2 | simple_majority/present_and_voting | 3 | 2 | 0 | ✓ | — | 通过 |
| vote_3 | amendment:amendment_1 | simple_majority/present_and_voting | 3 | 2 | 0 | ✓ | — | 通过 |
| vote_4 | draft:draft-1 | simple_majority/present_and_voting | 3 | 2 | 0 | ✓ | — | 通过 |

## 修正案

| id | 条款 | 操作 | 结果 |
|---|---|---|---|
| amendment_1 | 2 | replace | adopted |

## 结果

- 结果：**adopted**
- 草案版本：v1（`9532ab26db2a`）
- 票数：赞成 3 / 反对 2 / 弃权 0
- 需要用户批准：是

## 用户决定

- 决定：**approve**
- 理由：试点有明确期限、评估与退出机制，成本可控，同意试行。