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
4. 试点期满前一个月，由独立第三方（非图书馆管理部门）提交评估报告，逐项公开可核验的数据：夜间入馆人次与使用率、治安事件及安保响应记录、实际支出与年度结余变动。使用率门槛须在本试点启动前经议会决议确定并公示，不得中途下调；使用率低于该门槛、或试点期间发生重大治安事件、或支出超出列支预算，任一情形即触发自动退出，试点于期满之日无条件终止，无须另行表决。本试点不设自动续期，续办须由议会重新审议并另行表决通过。

版本哈希：`8ef30b4e4aa1`

## 时间线

| # | 事件 | 参与者 | 内容 |
|---|---|---|---|
| 1 | session_started | | topic=是否在社区图书馆增设夜间开放时段？, track=minimal |
| 2 | opened | | quorum_required=2 |
| 3 | stage_changed | | agenda |
| 4 | agenda_adopted | | items=['夜间开放试点'] |
| 5 | stage_changed | | general_debate |
| 6 | speech | lincoln | 主席先生，我支持这项试点，但请容许我讲明理由与限度。图书馆夜间开放，是让终日劳作的人也有读书之所——共同体的纽带正在于此。反对者的恐惧我听见了：治安、开支、无人问津。草案以年度结余列支、写明低使用即退出，这是审慎，不是怯懦。我唯一所惧... |
| 7 | speech | hamilton | 夜读可增民智、护秩序，试点本身我不反对，反对的是财源安排。年度结余是一次性之财，延长开放却是常设之费；以偶得养永费，信用必坏。请改三处：明定六个月经费上限与安保人头费；指定经常性收入，或写明期满即止、不得自动顺延；评估指标须于开始前锁... |
| 8 | speech | mandela | 议长，我支持这项试点，但请先问一句：今夜最需要图书馆的人，是否在场？清洁工、夜班护士、备考的孩子、不敢独行的女性——他们缺席，也许不是不需要，而是不安全、不便。因此我请求三点：评估不只看人次，更看谁被服务；夜间安保、照明与无障碍通道一... |
| 9 | motion_moved | hamilton | id=motion_1, type=close_debate, actor_id=hamilton, target_id=None, text=, status=proposed |
| 10 | vote_cast | lincoln | aye |
| 11 | vote_cast | hamilton | aye |
| 12 | vote_cast | mandela | aye |
| 13 | vote_closed | | id=vote_1, target_type=motion, target_id=motion_1, target_version=None, target_hash=, kind=procedural, rule=simple_ma... |
| 14 | stage_changed | | plenary_debate |
| 15 | amendment_proposed | lincoln | 试点期满前一个月，由独立第三方（非图书馆管理部门）提交评估报告，逐项公开可核验的数据：夜间入馆人次与使用率、治安事件及安保响应记录、实际支出与年度结余变动。使用率门槛须在本试点启动前经议会决议确定并公示，不得中途下调；使用率低于该门槛... |
| 16 | motion_moved | hamilton | id=motion_2, type=close_debate, actor_id=hamilton, target_id=None, text=, status=proposed |
| 17 | vote_cast | lincoln | nay |
| 18 | vote_cast | hamilton | aye |
| 19 | vote_cast | mandela | nay |
| 20 | vote_closed | | id=vote_2, target_type=motion, target_id=motion_2, target_version=None, target_hash=, kind=procedural, rule=simple_ma... |
| 21 | motion_moved | hamilton | id=motion_3, type=close_debate, actor_id=hamilton, target_id=None, text=, status=proposed |
| 22 | vote_cast | lincoln | aye |
| 23 | vote_cast | hamilton | aye |
| 24 | vote_cast | mandela | nay |
| 25 | vote_closed | | id=vote_3, target_type=motion, target_id=motion_3, target_version=None, target_hash=, kind=procedural, rule=simple_ma... |
| 26 | stage_changed | | amendment_vote |
| 27 | vote_cast | lincoln | aye |
| 28 | vote_cast | hamilton | aye |
| 29 | vote_cast | mandela | aye |
| 30 | vote_closed | | id=vote_4, target_type=amendment, target_id=amendment_1, target_version=0, target_hash=401bbd236e37, kind=substantive... |
| 31 | amendment_adopted | | amendment_id=amendment_1, draft_version=1, hash=8ef30b4e4aa1 |
| 32 | stage_changed | | final_vote |
| 33 | vote_cast | lincoln | aye |
| 34 | vote_cast | hamilton | nay |
| 35 | vote_cast | mandela | aye |
| 36 | vote_closed | | id=vote_5, target_type=draft, target_id=draft-1, target_version=1, target_hash=8ef30b4e4aa1, kind=substantive, rule=s... |
| 37 | awaiting_user | | pending_user |

## 表决

| id | 对象 | 规则 | 赞成 | 反对 | 弃权 | 法定人数 | 否决 | 结果 |
|---|---|---|---:|---:|---:|---|---|---|
| vote_1 | motion:motion_1 | simple_majority/present_and_voting | 3 | 0 | 0 | ✓ | — | 通过 |
| vote_2 | motion:motion_2 | simple_majority/present_and_voting | 1 | 2 | 0 | ✓ | — | 未通过 |
| vote_3 | motion:motion_3 | simple_majority/present_and_voting | 2 | 1 | 0 | ✓ | — | 通过 |
| vote_4 | amendment:amendment_1 | simple_majority/present_and_voting | 3 | 0 | 0 | ✓ | — | 通过 |
| vote_5 | draft:draft-1 | simple_majority/present_and_voting | 2 | 1 | 0 | ✓ | — | 通过 |

## 修正案

| id | 条款 | 操作 | 结果 |
|---|---|---|---|
| amendment_1 | 4 | replace | adopted |

## 结果

- 结果：**pending_user**
- 草案版本：v1（`8ef30b4e4aa1`）
- 票数：赞成 2 / 反对 1 / 弃权 0
- 需要用户批准：是