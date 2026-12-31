# 是否在社区图书馆增设夜间开放时段？

> session: `minimal-agent-001` · parliament: `minimal-001` · chamber: `plenary` · track: `minimal` · phase: `awaiting_user`

社区图书馆目前 18:00 闭馆，部分上班族与学生希望延长到 22:00。延长开放会增加人工、安保与能源成本，也可能影响周边居民。

## 参与者

| 姓名 | 角色 | 表决权 | 中立 |
|---|---|---|---|
| 议长 | 议长 | — | ✓ |
| 书记 | 书记 | — | ✓ |
| 亚伯拉罕·林肯 | 议员 | ✓ | — |
| 亚历山大·汉密尔顿 | 议员 | ✓ | — |
| 纳尔逊·曼德拉 | 议员 | ✓ | — |

## 议程

- **夜间开放试点**（decision）：是否举行为期 6 个月的夜间开放试点，并设置评估与退出机制。

## 草案

### 社区图书馆夜间开放试点方案（v1）

1. 自批准之日起，举行为期 6 个月的夜间开放试点。
2. 试点期间每周一至周五延长开放至 21:30，周末维持原时间。
3. 增设夜间安保与值班人员，预算从图书馆年度结余中列支。
4. 试点结束前一个月提交评估报告，报告须同时载明使用率、实际成本与夜间来访者构成；若使用率低于事先议定的阈值，或实际成本超出事先议定的上限，则试点自动退出。

版本哈希：`51182591896d`

## 时间线

| # | 事件 | 参与者 | 内容 |
|---|---|---|---|
| 1 | session_started | | topic=是否在社区图书馆增设夜间开放时段？, track=minimal |
| 2 | opened | | quorum_required=2 |
| 3 | stage_changed | | agenda |
| 4 | agenda_adopted | | items=['夜间开放试点'] |
| 5 | stage_changed | | general_debate |
| 6 | speech | lincoln | 议长先生，我支持这项试点，但请允许我以审慎的方式支持。延长夜间开放，是让更多劳作至晚的公民得以接近知识与自我提升的门径，这与自由自治的根基相合。然而有三点须明：其一，预算须真从结余列支，不可挪借他项，以免日后债台高筑；其二，安保与值班... |
| 7 | speech | hamilton | 议长先生，我原则上支持这项试点，但须以财政纪律为前提。延长开放是地方公共服务的细务，宪法并未禁止，然则凡支出必问：成本由谁承担，收益归谁？草案以年度结余列支，方向可嘉，但结余非恒常收入，若试点证明有效而欲长久，就必须有稳定、可预期的经... |
| 8 | speech | mandela | 议长先生，我支持这项试点，因为它把那些白天劳作、夜间才有片刻属于自己的人们重新纳入公共生活——这正是我们要问的：谁被排除在这个安排之外？但我提醒诸位，图书馆不是孤岛。若夜间开放只惠及有安全交通、有闲暇的人，那么最需要它的人仍被挡在门外... |
| 9 | motion_moved | lincoln | id=motion_1, type=close_debate, actor_id=lincoln, target_id=None, text=, status=proposed |
| 10 | vote_cast | lincoln | aye |
| 11 | vote_cast | hamilton | aye |
| 12 | vote_cast | mandela | aye |
| 13 | vote_closed | | id=vote_1, target_type=motion, target_id=motion_1, target_version=None, target_hash=, kind=procedural, rule=simple_ma... |
| 14 | stage_changed | | plenary_debate |
| 15 | amendment_proposed | lincoln | 试点结束前一个月提交评估报告，报告须同时载明使用率、实际成本与夜间来访者构成；若使用率低于事先议定的阈值，或实际成本超出事先议定的上限，则试点自动退出。|
| 16 | motion_moved | lincoln | id=motion_2, type=close_debate, actor_id=lincoln, target_id=None, text=, status=proposed |
| 17 | vote_cast | lincoln | aye |
| 18 | vote_cast | hamilton | aye |
| 19 | vote_cast | mandela | aye |
| 20 | vote_closed | | id=vote_2, target_type=motion, target_id=motion_2, target_version=None, target_hash=, kind=procedural, rule=simple_ma... |
| 21 | stage_changed | | amendment_vote |
| 22 | vote_cast | lincoln | aye |
| 23 | vote_cast | hamilton | aye |
| 24 | vote_cast | mandela | aye |
| 25 | vote_closed | | id=vote_3, target_type=amendment, target_id=amendment_1, target_version=0, target_hash=401bbd236e37, kind=substantive... |
| 26 | amendment_adopted | | amendment_id=amendment_1, draft_version=1, hash=51182591896d |
| 27 | stage_changed | | final_vote |
| 28 | vote_cast | lincoln | aye |
| 29 | vote_cast | hamilton | aye |
| 30 | vote_cast | mandela | aye |
| 31 | vote_closed | | id=vote_4, target_type=draft, target_id=draft-1, target_version=1, target_hash=51182591896d, kind=substantive, rule=s... |
| 32 | awaiting_user | | pending_user |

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
| amendment_1 | 4 | replace | adopted |

## 结果

- 结果：**pending_user**
- 草案版本：v1（`51182591896d`）
- 票数：赞成 3 / 反对 0 / 弃权 0
- 需要用户批准：是