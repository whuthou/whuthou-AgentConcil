# 是否暂停偿还国债利息，把资金转用于图书馆夜间开放？

> session: `un-like-micro-veto-003-assembly` · parliament: `un-like-micro-001` · chamber: `assembly` · track: `executive_micro_to_assembly` · phase: `completed`

部分议员提议暂停偿还国债利息 12 个月，把腾出的资金用于永久延长图书馆夜间开放。执行委员会先表决；若常任成员否决，则交大会复审。

【跨厅复审】上一议事厅对草案行使了否决（hamilton）。本厅不是重新审议原案，而是对否决进行公开复审；请说明你是维持否决、修改草案，还是支持继续。

## 参与者

| 姓名 | 角色 | 表决权 | 中立 |
|---|---|---|---|
| 议长 | 议长 | — | ✓ |
| 书记 | 书记 | — | ✓ |
| 亚历山大·汉密尔顿 | 议员 | ✓ | — |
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
| 5 | stage_changed | | general_debate |
| 6 | speech | hamilton | 议长先生，我坚决反对这份草案。国债利息不是可随意挪用的零钱，而是国家信用的基石；一旦开了暂停偿付的先例，联邦政府的借贷能力与信誉将一并崩塌，日后连图书馆的屋顶都修不起。图书馆夜间开放纵有价值，也应从经常性税收或专项拨款中筹措，而非牺牲... |
| 7 | speech | lincoln | 议长先生，我赞同汉密尔顿先生对信用的忧虑。暂停国债利息，哪怕只十二个月，也会给未来留下一个危险的先例：凡有急用，便可先动债主的钱。图书馆夜间开放是好事，但好事若以毁约为代价，便不再是好事。草案第4条不设恢复时间表，等于把违约制度化，我... |
| 8 | speech | mandela | 议长先生，我理解汉密尔顿与林肯对信用的珍视——法治与契约，正是我们走出压迫的基石，我不会轻动。但请允许我问一句：谁被排除在这个安排之外？是那些白天工作、只能在夜里读书的工人与学生。我支持夜间开放，却不支持以违约换取。草案第4条不设恢复... |
| 9 | motion_moved | hamilton | id=motion_1, type=close_debate, actor_id=hamilton, target_id=None, text=, status=proposed |
| 10 | vote_cast | hamilton | aye |
| 11 | vote_cast | lincoln | aye |
| 12 | vote_cast | mandela | aye |
| 13 | vote_closed | | id=vote_1, target_type=motion, target_id=motion_1, target_version=None, target_hash=, kind=procedural, rule=simple_ma... |
| 14 | stage_changed | | plenary_debate |
| 15 | amendment_proposed | hamilton | 第4条改为：暂停偿债所腾出的资金须逐笔登记，并在12个月期满前由财政部长向议会提交完整账目；自第13个月起自动恢复全额偿付国债利息，任何延长须经议会两院以三分之二多数另行立法批准，且须同时指定替代税源。|
| 16 | motion_moved | hamilton | id=motion_2, type=close_debate, actor_id=hamilton, target_id=None, text=, status=proposed |
| 17 | vote_cast | hamilton | aye |
| 18 | vote_cast | lincoln | aye |
| 19 | vote_cast | mandela | aye |
| 20 | vote_closed | | id=vote_2, target_type=motion, target_id=motion_2, target_version=None, target_hash=, kind=procedural, rule=simple_ma... |
| 21 | stage_changed | | amendment_vote |
| 22 | vote_cast | hamilton | aye |
| 23 | vote_cast | lincoln | nay |
| 24 | vote_cast | mandela | nay |
| 25 | vote_closed | | id=vote_3, target_type=amendment, target_id=amendment_1, target_version=0, target_hash=98c2dc7ceb62, kind=substantive... |
| 26 | stage_changed | | final_vote |
| 27 | vote_cast | hamilton | nay |
| 28 | vote_cast | lincoln | nay |
| 29 | vote_cast | mandela | nay |
| 30 | vote_closed | | id=vote_4, target_type=draft, target_id=draft-1, target_version=0, target_hash=98c2dc7ceb62, kind=substantive, rule=s... |
| 31 | session_completed | | rejected |

## 表决

| id | 对象 | 规则 | 赞成 | 反对 | 弃权 | 法定人数 | 否决 | 结果 |
|---|---|---|---:|---:|---:|---|---|---|
| vote_1 | motion:motion_1 | simple_majority/present_and_voting | 3 | 0 | 0 | ✓ | — | 通过 |
| vote_2 | motion:motion_2 | simple_majority/present_and_voting | 3 | 0 | 0 | ✓ | — | 通过 |
| vote_3 | amendment:amendment_1 | simple_majority/present_and_voting | 1 | 2 | 0 | ✓ | — | 未通过 |
| vote_4 | draft:draft-1 | simple_majority/present_and_voting | 0 | 3 | 0 | ✓ | — | 未通过 |

## 修正案

| id | 条款 | 操作 | 结果 |
|---|---|---|---|
| amendment_1 | 4 | replace | rejected |

## 结果

- 结果：**rejected**
- 草案版本：v0（`98c2dc7ceb62`）
- 票数：赞成 0 / 反对 3 / 弃权 0
- 需要用户批准：是
- 说明：未达门槛