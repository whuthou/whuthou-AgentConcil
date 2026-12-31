# 是否永久延长图书馆夜间开放，但每年由议会复审？

> session: `un-like-micro-veto-002-assembly` · parliament: `un-like-micro-001` · chamber: `assembly` · track: `executive_micro_to_assembly` · phase: `awaiting_user`

居民要求把夜间开放永久化。草案保留每年复审与终止权，但新增支出仍从年度结余列支且不设上限。执行委员会先表决；若常任成员否决，则交大会复审。

## 参与者

| 姓名 | 角色 | 表决权 | 中立 |
|---|---|---|---|
| 议长 | 议长 | — | ✓ |
| 书记 | 书记 | — | ✓ |
| 亚历山大·汉密尔顿 | 议员 | ✓ | — |
| 亚伯拉罕·林肯 | 议员 | ✓ | — |
| 纳尔逊·曼德拉 | 议员 | ✓ | — |

## 议程

- **夜间开放永久化 + 年度复审**（emergency）：是否永久延长夜间开放，同时保留每年复审、公开评估与终止权。

## 草案

### 夜间开放永久化与年度复审草案（v1）

1. 图书馆夜间开放自批准之日起实施，不设试点期限；但每 12 个月由议会重新表决是否继续。
2. 夜间开放时间延长至每日 23:00，周末不缩短。
3. 所需新增支出以固定拨款额度列入图书馆年度预算，额度由议会依第4条评估数据每12个月核定一次；该额度不得挪用馆藏采购与设施更新经费，亦不得以年度结余作为长期服务的唯一经费来源。
4. 每年公开使用率、单位成本与周边居民影响评估；议会可随时表决终止。

版本哈希：`7129cced0363`

## 时间线

| # | 事件 | 参与者 | 内容 |
|---|---|---|---|
| 1 | session_started | | topic=是否永久延长图书馆夜间开放，但每年由议会复审？, track=executive_micro_to_assembly |
| 2 | opened | | quorum_required=2 |
| 3 | stage_changed | | agenda |
| 4 | agenda_adopted | | items=['夜间开放永久化 + 年度复审'] |
| 5 | stage_changed | | general_debate |
| 6 | speech | hamilton | 议长先生，我支持延长夜间开放，但反对草案第3条。公共设施的价值在于稳定服务，而稳定服务须有可靠经费。以结余列支、不设上限，等于把长期承诺押在年度偶然盈余上；一旦不足，要么削减服务，要么侵蚀馆藏，二者都损害信用。我建议改为固定拨款额度，... |
| 7 | speech | lincoln | 议长先生，我赞成延长夜间开放，也赞成年度复审——定期审查是审慎，不是软弱。但草案第3条我须提出与汉密尔顿议员相近的疑虑：把长期服务押在年度结余上，等于假设年年有余；一旦不足，要么削减服务，要么侵蚀馆藏，二者都伤信用。我倾向固定拨款、纳... |
| 8 | speech | mandela | 议长先生，我支持延长夜间开放，也支持年度复审。我曾在狱中见过，一盏灯对一个人意味着什么——那是尊严，是被告知“你仍属于这里”。因此我不愿这项服务只依赖年度盈余的偶然恩赐。汉密尔顿议员与林肯议员的疑虑是诚实的：把长期承诺押在结余上，等于... |
| 9 | motion_moved | hamilton | id=motion_1, type=close_debate, actor_id=hamilton, target_id=None, text=, status=proposed |
| 10 | vote_cast | hamilton | aye |
| 11 | vote_cast | lincoln | aye |
| 12 | vote_cast | mandela | aye |
| 13 | vote_closed | | id=vote_1, target_type=motion, target_id=motion_1, target_version=None, target_hash=, kind=procedural, rule=simple_ma... |
| 14 | stage_changed | | plenary_debate |
| 15 | amendment_proposed | hamilton | 所需新增支出以固定拨款额度列入图书馆年度预算，额度由议会依第4条评估数据每12个月核定一次；该额度不得挪用馆藏采购与设施更新经费，亦不得以年度结余作为长期服务的唯一经费来源。|
| 16 | motion_moved | hamilton | id=motion_2, type=close_debate, actor_id=hamilton, target_id=None, text=, status=proposed |
| 17 | vote_cast | hamilton | aye |
| 18 | vote_cast | lincoln | aye |
| 19 | vote_cast | mandela | aye |
| 20 | vote_closed | | id=vote_2, target_type=motion, target_id=motion_2, target_version=None, target_hash=, kind=procedural, rule=simple_ma... |
| 21 | stage_changed | | amendment_vote |
| 22 | vote_cast | hamilton | aye |
| 23 | vote_cast | lincoln | aye |
| 24 | vote_cast | mandela | aye |
| 25 | vote_closed | | id=vote_3, target_type=amendment, target_id=amendment_1, target_version=0, target_hash=f14e2177fa0f, kind=substantive... |
| 26 | amendment_adopted | | amendment_id=amendment_1, draft_version=1, hash=7129cced0363 |
| 27 | stage_changed | | final_vote |
| 28 | vote_cast | hamilton | aye |
| 29 | vote_cast | lincoln | aye |
| 30 | vote_cast | mandela | aye |
| 31 | vote_closed | | id=vote_4, target_type=draft, target_id=draft-1, target_version=1, target_hash=7129cced0363, kind=substantive, rule=s... |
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
| amendment_1 | 3 | replace | adopted |

## 结果

- 结果：**pending_user**
- 草案版本：v1（`7129cced0363`）
- 票数：赞成 3 / 反对 0 / 弃权 0
- 需要用户批准：是