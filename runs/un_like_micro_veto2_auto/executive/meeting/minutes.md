# 是否永久延长图书馆夜间开放，但每年由议会复审？

> session: `un-like-micro-veto-002-executive` · parliament: `un-like-micro-001` · chamber: `executive` · track: `executive_micro_to_assembly` · phase: `awaiting_user`

居民要求把夜间开放永久化。草案保留每年复审与终止权，但新增支出仍从年度结余列支且不设上限。执行委员会先表决；若常任成员否决，则交大会复审。

## 参与者

| 姓名 | 角色 | 表决权 | 中立 |
|---|---|---|---|
| 主席 | 主席 | — | ✓ |
| 书记 | 书记 | — | ✓ |
| 亚历山大·汉密尔顿 | 常任成员 | ✓ | — |
| 亚伯拉罕·林肯 | 议员 | ✓ | — |
| 纳尔逊·曼德拉 | 议员 | ✓ | — |

## 议程

- **夜间开放永久化 + 年度复审**（emergency）：是否永久延长夜间开放，同时保留每年复审、公开评估与终止权。

## 草案

### 夜间开放永久化与年度复审草案（v0）

1. 图书馆夜间开放自批准之日起实施，不设试点期限；但每 12 个月由议会重新表决是否继续。
2. 夜间开放时间延长至每日 23:00，周末不缩短。
3. 所需新增支出从图书馆年度结余中列支，不设预算上限；结余不足时不得挪用馆藏采购与设施更新经费。
4. 每年公开使用率、单位成本与周边居民影响评估；议会可随时表决终止。

版本哈希：`f14e2177fa0f`

## 时间线

| # | 事件 | 参与者 | 内容 |
|---|---|---|---|
| 1 | session_started | | topic=是否永久延长图书馆夜间开放，但每年由议会复审？, track=executive_micro_to_assembly |
| 2 | opened | | quorum_required=2 |
| 3 | stage_changed | | agenda |
| 4 | agenda_adopted | | items=['夜间开放永久化 + 年度复审'] |
| 5 | stage_changed | | plenary_debate |
| 6 | amendment_proposed | hamilton | 所需新增支出从图书馆年度结余中列支，并设年度上限，其数额由议会依财务官所报单位成本核定；结余不足时不得挪用馆藏采购与设施更新经费，亦不得以任何形式由联邦财政兜底或举债弥补。|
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
| 19 | vote_cast | lincoln | nay |
| 20 | vote_cast | mandela | nay |
| 21 | vote_closed | | id=vote_3, target_type=amendment, target_id=amendment_1, target_version=0, target_hash=f14e2177fa0f, kind=substantive... |
| 22 | stage_changed | | final_vote |
| 23 | vote_cast | hamilton | aye |
| 24 | vote_cast | lincoln | aye |
| 25 | vote_cast | mandela | aye |
| 26 | vote_closed | | id=vote_4, target_type=draft, target_id=draft-1, target_version=0, target_hash=f14e2177fa0f, kind=substantive, rule=t... |
| 27 | awaiting_user | | pending_user |

## 表决

| id | 对象 | 规则 | 赞成 | 反对 | 弃权 | 法定人数 | 否决 | 结果 |
|---|---|---|---:|---:|---:|---|---|---|
| vote_1 | motion:motion_1 | two_thirds/all_seats | 1 | 2 | 0 | ✓ | — | 未通过 |
| vote_2 | motion:motion_2 | two_thirds/all_seats | 2 | 1 | 0 | ✓ | — | 通过 |
| vote_3 | amendment:amendment_1 | two_thirds/all_seats | 1 | 2 | 0 | ✓ | — | 未通过 |
| vote_4 | draft:draft-1 | two_thirds/all_seats | 3 | 0 | 0 | ✓ | — | 通过 |

## 修正案

| id | 条款 | 操作 | 结果 |
|---|---|---|---|
| amendment_1 | 3 | replace | rejected |

## 结果

- 结果：**pending_user**
- 草案版本：v0（`f14e2177fa0f`）
- 票数：赞成 3 / 反对 0 / 弃权 0
- 需要用户批准：是