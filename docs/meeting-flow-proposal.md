# 会议流程方案：联合国宪章 / 联大 / 安理会 的“双轨议会”改编

> 目标：为 Council 的 Agent 议会设计一套可执行、可审计、可裁决的会议流程。  
> 研究对象：《联合国宪章》、联合国大会议事规则、联合国安理会暂行议事规则与工作方法。  
> 结论先行：**不建议原样照搬联合国，而是抽取“大会轨道 + 执行轨道 + 宪制轨道 + 用户御准”四种机制，分期实现。**

---

## 一、结论摘要

1. **双轨制**：
   - **大会轨道（Assembly Track）**：默认轨道。所有议员参加，程序最完整，适合开放议程、方向性讨论、普通决策。
   - **执行轨道（Executive Track）**：小规模、快速、可带否决权，适合紧急/安全/执行类事项；只有用户明确授权时才产生“约束性”结果。
   - **宪制轨道（Constitutional Track）**：修改议会自身规则、席位、否决权、常任成员等，需要超高门槛 + 用户批准。
2. **用户是宪制权威，不是议员**：用户不参加日常表决，但保留批准/否决/退回、召集紧急会议、决定是否授予约束力的权力。
3. **程序归代码，内容归模型**：状态机、动议合法性、计票、法定人数、否决、纪要由确定性引擎执行；Agent 只负责发言、提案、修正、投票理由。
4. **分阶段实现**：
   - Phase 1：大会轨道 + 动议 + 表决 + 纪要。
   - Phase 2：执行轨道 + 否决 + 否决后审查。
   - Phase 3：宪制轨道 + 用户御准 + 与现有 persona/session 编译打通。
5. **不照搬的部分**：主权国家法理、外交豁免、语言/证书程序、选举全套机制、制裁/维和执法；这些与 Agent 议会无关，除非游戏情景明确需要。

---

## 二、联合国机制研究要点

### 2.1 联大：广泛、平等、以建议为主

| 机制 | 联合国做法 | 对 Council 的启示 |
|---|---|---|
| 席位与票权 | 所有会员国，一国一票（《宪章》第 9、18 条） | 默认一人/一席一票；permanent 只在执行轨道存在 |
| 重要问题门槛 | 重要问题 2/3 出席并参加表决；其他简单多数（第 18 条；议事规则第 83、85 条） | 配置 `important_topics`，默认 2/3 |
| 弃权 | “出席并参加表决”只算赞成/反对，弃权不算（议事规则第 86 条） | 弃权记录在案，但不进分母 |
| 决议效力 | 多为建议；预算、准入等有特定效力（第 10–17 条） | 默认“建议”，用户批准后才生效；预算/规则类可特殊处理 |
| 议程 | 秘书长拟临时议程；总务委员会审查并向大会建议（议事规则第 12–24、38–44 条） | 设“总务委员会”阶段：筛选、排序、分配委员会 |
| 一般性辩论 | 开场陈述，不立即表决 | 第一阶段只定框架，不投票 |
| 委员会 | 六个主要委员会：裁军与国际安全、经济与金融、社会人道文化、特别政治与非殖民化、行政与预算、法律（议事规则第 96–133 条） | MVP 先做 3 个委员会，后续扩到 6 个 |
| 提案与修正 | 书面提交、提前散发；修正案先表决；多个修正案从“离原案最远”的开始（第 78、90 条） | 结构化 `Amendment`，按距离排序；禁止全文重写 |
| 程序动议 | 暂停会议 > 休会 > 暂停辩论 > 终止辩论（第 77 条） | 引擎固定优先级，不允许“插队” |
| 表决方式 | 举手/起立，可要求唱名；可分段表决；可解释投票（第 87–89 条） | 默认记名；关键表决强制 roll-call；解释投票单独记录 |
| 平票 | 非选举事项 48 小时内再投一次，仍平则视为否决（第 95 条） | 第二轮在下一阶段；仍平 = 维持现状/否决 |
| 重新审议 | 已通过/否决的提案，同会期重新审议需 2/3（第 81 条） | 防止无限翻案；需 2/3 |
| 新成员 | 安理会推荐 + 联大 2/3（第 4 条；议事规则第 136 条） | “扩充席位”可复用：执行轨道推荐 + 大会 2/3 + 用户 |

### 2.2 安理会：小规模、连续、可带否决

| 机制 | 联合国做法 | 对 Council 的启示 |
|---|---|---|
| 组成 | 15 国，5 常任 + 10 选举（《宪章》第 23 条） | 执行轨道默认 15 席、5 常任；可配置为更小规模 |
| 表决 | 程序事项 9 票；实质事项 9 票且含五常同意（第 27 条） | 程序门槛与实质门槛分开；常任否决只对实质事项 |
| 弃权 | 实践中弃权不构成否决；第 27 条要求“同意票” | 弃权记录，不阻断；否决必须是明确反对 |
| 争端当事方 | 第 27(3) 条：第六章/第 52(3) 条下当事方应回避 | 可配置“当事方回避”；与“元议程自利不强制回避”区分 |
| 效力 | 安理会决定有约束力（第 25 条） | 只有用户明确授权时才绑定；默认建议 |
| 工作方法 | 主席轮值、月度工作计划、闭门磋商、公开辩论、pen-holder、silence procedure、主席声明、新闻谈话、Arria 公式 | 引入执笔人、闭门起草、默许程序，提高效率 |
| 记录 | 正式会议逐字记录；决议、主席声明、新闻谈话 | 正式会议全记录；闭门磋商只留摘要 |
| 僵局 | 否决后联大辩论（76/262）、紧急特别会议（377 A(V)） | 否决不是终点，必须进入审查/复审/用户裁决 |

### 2.3 僵局与修正机制

- **联合一致共策和平（Uniting for Peace, 1950）**：安理会未能履行维护和平责任时，联大可召开紧急特别会议。1950 年以来已召开 11 次紧急特别会议。
- **否决权倡议（76/262, 2022）**：每次安理会否决后，联大在 **10 个工作日内** 开会辩论；若联大已就同一局势召开紧急特别会议，则不另行辩论；联大主席可总结并提出行动建议。
- **宪章修正（第 108 条）**：联大 2/3 通过 + 2/3 会员国批准，且必须包括全部五常。
- **审查会议（第 109 条）**：联大 2/3 + 安理会 9 票可召开审查会议；会议 2/3 建议的修改，仍需 2/3 会员国批准且包括全部五常。
- **启示**：否决/僵局必须有“出口”：复审、紧急会议、调解、用户裁决；否则议会会被少数派永久锁死。

---

## 三、改编原则

1. **双轨而非单院**：联大与安理会不是“谁大谁小”，而是两种决策逻辑。Council 需要同时支持“广泛审议”和“快速执行”。
2. **程序确定性**：所有状态转换、合法动议、票数计算由代码完成；模型不能“宣布自己赢了”。
3. **用户御准**：所有结果默认是“建议”；只有用户明确授权或批准，才成为最终决定。
4. **可配置而非硬编码**：席位、常任成员、否决范围、门槛、委员会数量、时间限制都应可配置。
5. **可审计**：动议、附议、表决、解释、否决、回避、裁决、用户决定全部写入纪要。
6. **角色与程序分离**：persona 只提供思想与立场；议长/书记/事实核查是程序角色。
7. **时间/预算硬约束**：每阶段有发言时限、轮次上限、token 预算；超时自动进入下一阶段或休会。

---

## 四、角色映射

| 联合国角色 | Council 角色 | 说明 |
|---|---|---|
| 会员国 | 议员 / persona | 有表决权；可被分配为 proposer / opposition / independent / whip |
| 联合国大会 | Assembly | 默认全体会议；建议性 |
| 安全理事会 | Executive Council | 小规模；执行/紧急事项；可带否决 |
| 五常 | Permanent Members | 可配置的 5 个席位；仅执行轨道有否决 |
| 秘书长/秘书处 | Lead / Secretariat | 议程、文件、法律意见、记录；不投票 |
| 联大主席 | President / Speaker | 程序主持；不投票；裁决可被多数推翻 |
| 总务委员会 | General Committee | 议程筛选、排序、分配委员会 |
| 主要委员会 | Main Committees | 起草、修订、形成报告 |
| 决议执笔人 | Pen-holder | 牵头起草；其他人提修正案 |
| 观察员/请愿者 | Observer | 可受邀发言，无表决权 |
| 国际法院/法律顾问 | Legal Adviser（可选） | 程序与合规意见；不投票 |
| 会员国国民/人类 | **User / Charter Authority** | 最终批准、否决、退回、召集紧急会议 |

建议：

- **Lead 不兼任议长**。Lead 作为秘书长/秘书处负责流程与文件；议长由议员中选举或轮值，避免“裁判兼运动员”。
- **书记**负责版本、计票、纪要；**事实核查**负责证据；两者中立、无表决权。
- 用户不是“第 N 个议员”，而是宪制权威；用户决定不出现在日常点名表决中。

---

## 五、轨道设计

### 5.1 三条轨道

| 轨道 | 适用 | 席位 | 门槛 | 产出效力 |
|---|---|---|---|---|
| **Assembly** | 开放议程、方向性讨论、普通决策 | 全体议员 | 简单多数；重要问题 2/3 | 建议；用户批准后生效 |
| **Executive** | 紧急、安全、执行类；游戏中的危机决策 | 9–15（可配置） | 程序 9/15；实质 9/15 + 常任同意 | 默认建议；用户授权后可绑定 |
| **Constitutional** | 修改议会规则、席位、否决权、常任成员 | 全体 + 执行轨道 | 2/3 全体 + 全体常任同意 + 用户批准 | 生效需用户批准 |

### 5.2 轨道选择

由 Session Brief 的字段决定，不由 Agent 临时决定：

```yaml
track: assembly | executive | constitutional
agenda_type: open | decision | meta
urgency: normal | urgent | emergency
domain: general | security | budget | legal | institutional
```

规则：

1. `agenda_type: meta` → **Constitutional**（或先 Assembly 讨论，再转 Constitutional 表决）。
2. `urgency: emergency` 或 `domain: security` 且用户授权 → **Executive**。
3. 其他 → **Assembly**。
4. 轨道选择有争议时：总务委员会建议，Assembly 简单多数确认；不能由单个 Agent 自行切换。
5. 跨轨道：Executive 可通过“建议”提交 Assembly 2/3 批准；Constitutional 表决前可先经 Assembly 一般性辩论。

---

## 六、会议状态机

```text
convoked
  → agenda_set
  → general_debate
  → committee_referral
  → committee_drafting
  → committee_report
  → plenary_debate
  → amendment_vote
  → final_vote
  → [executive_review]        # 仅执行轨道/跨轨道
  → [deadlock_resolution]     # 否决/未达门槛
  → user_ratification
  → adopted | rejected | returned
  → archived
```

可循环：

- `reconsideration`：2/3 重新审议，回到 `plenary_debate`。
- `emergency_session`：跳过委员会，直接 plenary + final vote。
- `veto_review`：否决后进入 Assembly 辩论，再回到 `final_vote` 或 `user_ratification`。
- `conciliation`：僵局时成立小型调解组，形成新草案后回到 `committee_report`。

### 阶段表

| 阶段 | 主持/负责 | 输入 | 产出 | 允许动议 | 退出条件 | 时间盒 |
|---|---|---|---|---|---|---|
| `convoked` | Lead/Secretariat | Session Brief、席位、规则 | 点名、法定人数确认、议程草案 | 程序问题、休会 | 达法定人数 | 1 轮 |
| `agenda_set` | President + General Committee | 临时议程、补充项 | 议程、优先级、委员会分配 | 纳入/删除/调整议程、搁置 | Assembly 通过议程 | 1–2 轮 |
| `general_debate` | President | 议程、PositionBrief | 各方开场陈述、问题清单 | 程序问题、暂停/终止辩论 | 名单发言完毕或终止辩论 | 每人不超限 |
| `committee_referral` | President/General Committee | 议程项、草案 | 委员会分配、pen-holder | 交付委员会、合并 | 分配完成 | 1 轮 |
| `committee_drafting` | Committee Chair | 立场简报、资料 | 草案、修正案、委员会报告 | 修正、分段、休会、闭门磋商 | 委员会简单多数通过报告 | 多轮/可闭门 |
| `committee_report` | Committee Chair/Rapporteur | 委员会报告 | 提交 plenary 的文本 | 接收报告、要求讨论 | 报告提交 | 1 轮 |
| `plenary_debate` | President | 报告、修正案 | 辩论记录、修正案清单 | 修正、程序动议、终止辩论 | 终止辩论/名单结束 | 每人不超限 |
| `amendment_vote` | President/Clerk | 修正案 | 修正结果、合并文本 | 分段、撤回、重新排序 | 所有修正案处理完 | 1–2 轮 |
| `final_vote` | President/Clerk | 最终文本 | 表决结果、解释投票 | 唱名、分段、程序问题 | 票数达标/不达标 | 1 轮 |
| `executive_review` | Executive Council | Assembly 结果/执行草案 | 执行决定/否决 | 否决、修正、休会 | 9 票 + 常任同意/否决 | 1–2 轮 |
| `deadlock_resolution` | President + Lead | 否决/未达标记录 | 复审、紧急会议、调解、用户选项 | 紧急会议、调解、重新审议 | 产生新路径/移交用户 | 硬上限 |
| `user_ratification` | User | 决定简报、少数派报告、利益冲突 | 批准/否决/退回 | — | 用户决定 | 用户时间 |
| `archived` | Clerk | 全部记录 | 纪要、决议、审计包 | — | — | — |

---

## 七、表决规则

### 7.1 Assembly

- **法定人数**：开会可 1/3 到场；作出决定需过半数到场（参考联大议事规则第 67 条）。Agent 议会可配置为“全体席位的过半数”。
- **简单多数**：赞成 > 反对。
- **重要问题 2/3**：赞成 ≥ 2/3 of（赞成 + 反对），弃权不计入分母。重要问题清单可配置，默认包括：
  - 和平/安全建议；
  - 新议员准入/席位扩展；
  - 预算；
  - 暂停/除名；
  - 议事规则修改。
- **弃权**：记录，不计入“出席并参加表决”。
- **平票**：下一阶段再投一次；仍平 = 否决/维持现状（参考第 95 条）。
- **表决方式**：默认记名唱名；可要求分段表决；选举用无记名。
- **解释投票**：投票前后可解释；提案人不能解释自己的提案；秘密投票不解释。
- **修正案顺序**：先修正案、后最终文本；多个修正案从“离原案最远”的开始（第 90 条）。
- **重新审议**：2/3（第 81 条）。

### 7.2 Executive

- **席位**：默认 15；可配置为 9/11/15。
- **法定人数**：9/15（或 `ceil(2/3 × seats)`）。
- **程序事项**：9 票（不要求常任同意）。
- **实质事项**：9 票且所有常任成员投赞成（或至少不投反对；按“弃权不构成否决”处理）。
- **否决**：仅常任成员、仅实质事项、仅明确反对票；否决记录理由。
- **当事方回避**：如某议员是争端当事方，可配置为回避；元议程自利不强制回避（按用户决定）。
- **约束力**：默认建议；只有用户明确授权 `binding: true` 时，执行轨道决定才绑定。

### 7.3 Constitutional

- **门槛**：2/3 全体席位（不是“出席并参加表决”）+ 全体常任成员同意 + 用户批准。
- **席位扩展**：执行轨道推荐 + Assembly 2/3 + 用户批准（参考《宪章》第 4 条、联大规则第 136 条）。
- **否决权改革**：属于宪制修正；若现有常任成员否决，可启用“审查会议”路径（参考第 109 条：联大 2/3 + 执行轨道 9 票召开；最终仍需 2/3 批准且含全部常任）。
- **用户批准**：不可绕过；用户可否决、退回、要求重新审议。

### 7.4 票数计算原则

- 只由代码计算；Agent 只提交 `{choice, rationale, confidence}`。
- 每次表决绑定 `document_version` 哈希；文本变了必须重投。
- 记录：赞成/反对/弃权名单、门槛、分母、是否达到法定人数、是否触发否决。
- 平票/未达标不能由议长“裁定通过”。

---

## 八、动议系统

### 8.1 动议类型

| 动议 | 效果 | 谁可提 | 辩论 | 门槛 | 备注 |
|---|---|---|---|---|---|
| 程序问题（point of order） | 立即裁决程序争议 | 任何议员 | 不辩论 | 议长裁决；可上诉，多数推翻 | 不得借机谈实质 |
| 暂停会议 | 短暂停止 | 任何议员 | 不辩论 | 简单多数 | 最高优先级 |
| 休会 | 结束本次会议 | 任何议员 | 不辩论 | 简单多数 | 次高 |
| 暂停辩论 | 推迟议题 | 任何议员 | 2 赞成/2 反对 | 简单多数 | 第三 |
| 终止辩论 | 进入表决 | 任何议员 | 2 反对发言 | 简单多数 | 第四 |
| 交付委员会 | 转委员会起草 | 任何议员 | 2 赞成/2 反对 | 简单多数 | 可合并/拆分 |
| 分段表决 | 对部分条款单独表决 | 任何议员 | 2 赞成/2 反对 | 简单多数 | 通过后整体再投 |
| 修正 | 修改文本 | 任何议员 | 按修正规则 | 按议题门槛 | 必须先于最终文本 |
| 撤回 | 撤回提案/修正 | 提案人 | 不辩论 | 无需表决 | 未修正前可撤回 |
| 重新审议 | 翻案 | 任何议员 | 2 反对发言 | 2/3 | 同会期限制 |
| 请求情报 | 要求 Lead 补充接口/数据 | 任何议员 | 简短 | 简单多数 | 游戏/情报不足场景 |
| 回避动议 | 要求某议员回避 | 任何议员 | 简短 | 简单多数 | 议会也可废除回避规则 |
| 否决 | 阻断实质决定 | 常任成员 | 不辩论 | 明确反对 | 仅执行轨道 |

### 8.2 优先级

按联大规则第 77 条的精神：

```text
程序问题 > 暂停会议 > 休会 > 暂停辩论 > 终止辩论 > 其他动议/提案
```

引擎必须按此顺序处理，不能由 Agent 插队。

---

## 九、否决、僵局与出口

### 9.1 否决设计

- **只在执行轨道**：Assembly 无否决；Constitutional 用“全体常任同意”而非“否决”表述。
- **只对实质事项**：程序动议不可否决。
- **弃权不等于否决**：常任成员弃权不阻断；必须明确反对。
- **否决必须说明理由**，并记录在纪要。
- **否决后自动触发**：
  1. 否决方在 1 轮内解释；
  2. Assembly 在 10 个工作日内（模拟为下一阶段）辩论；
  3. 可选择：维持现状、修改草案再投、召开紧急会议、移交用户。
- **可选覆盖**：默认不允许；如启用，需 Assembly 2/3 全体 + 用户批准。是否启用由用户配置。

### 9.2 僵局出口

| 出口 | 触发 | 结果 |
|---|---|---|
| 重新审议 | 2/3 | 回到辩论 |
| 调解/磋商小组 | 简单多数或议长提议 | 新草案 |
| 紧急特别会议 | 执行轨道失败/否决 | 跳过委员会，直接 plenary |
| 联合一致共策和平（改编） | 执行轨道未能履行 | Assembly 接管，形成建议 |
| 否决后审查 | 否决 | Assembly 辩论 + 用户选项 |
| 用户裁决 | 任何僵局 | 用户批准/否决/退回/指定新议程 |
| 日落/复审条款 | 草案设计 | 到期自动复审，避免永久锁死 |

### 9.3 与联合国的关键差异

- **没有主权国家法理**：Agent 不是国家，不能主张主权豁免；所有冲突是“角色立场冲突”。
- **没有强制执法**：执行轨道的“约束力”来自用户授权，不来自武力/制裁。
- **分类争议简化**：联合国存在“双重否决”（先否决“这是程序问题”的动议）；Council 建议在 Session Brief 中预先分类，议长裁决可被多数推翻，不允许对“分类”行使否决。
- **否决权改革悖论**：现有常任成员可否决取消自身否决权。Council 用“宪制轨道 + 审查会议路径 + 用户批准”处理，但最终仍需常任同意；这是现实制度的镜像，不应假装能自动绕过。

---

## 十、案例：“议会改革”

Session Brief：

```yaml
agenda_type: meta
track: constitutional
topic: 议会改革：常任理事、一票否决、扩充席位
current_rules: ...
options: [设立常任理事, 启用一票否决, 扩充议员席位, 维持现状]
```

流程：

1. **convoked**：确认席位、现行规则、法定人数。
2. **agenda_set**：总务委员会把“常任理事/否决/扩席”拆成三个议程项；决定先讨论“常任理事”。
3. **general_debate**：各议员用 PositionBrief 说明制度哲学与利益冲突；不投票。
4. **committee_referral**：交付“制度与法律委员会”（第六委员会改编）。
5. **committee_drafting**：
   - pen-holder 起草《常任理事设立草案》；
   - 其他议员提交修正案（席位分配、任期、日落条款、回避规则）；
   - 委员会简单多数通过报告。
6. **plenary_debate + amendment_vote**：
   - 修正案先表决；按“离原案最远”排序；
   - 分段表决（例如“常任理事是否拥有否决权”单独表决）。
7. **final_vote**：
   - 宪制轨道：2/3 全体 + 全体常任同意 + 用户批准；
   - 若涉及扩席：先走执行轨道推荐 + Assembly 2/3，再 constitutional 确认。
8. **user_ratification**：用户批准/否决/退回；记录理由。
9. **archived**：纪要、版本、利益冲突披露、少数派报告。

### “一票否决”的特殊处理

- 若提案是“启用一票否决”：属于宪制修正，需 2/3 全体 + 全体常任同意 + 用户批准。
- 若提案是“废除一票否决”：同样需要全体常任同意；现有常任成员可以否决改革。
- 若启用“审查会议”路径：Assembly 2/3 + Executive 9 票可召开审查会议（第 109 条改编）；会议 2/3 建议仍需 2/3 批准且含全部常任。
- **用户角色**：用户可以在僵局中决定是否召集审查会议、是否接受现状、是否退回重审；但不能绕过常任同意直接修改宪制——除非用户明确选择“例外裁决”，并记录为制度危机。

### 回避

- 议员涉及自身权力时，**不强制回避**；由议员自行披露/决定。
- Assembly 可以表决要求某议员回避，也可以表决废除回避规则。
- 所有披露、回避、拒绝回避都写入纪要。
- 若议员是争端当事方（非元议程），可配置“当事方回避”，参考安理会第 27(3) 条。

---

## 十一、案例：游戏/情景决策

```yaml
agenda_type: decision
track: executive        # 危机/安全；否则 assembly
world_state:
  game: Stellaris
  faction: ...
  date: ...
  state: {resources: ..., fleets: ..., threats: ...}
  available_actions: [...]
  constraints: [...]
  intelligence_gaps: [...]
user_authority: [最终选择, 是否执行]
```

流程：

1. **convoked**：Lead 提供世界状态、可用行动、情报缺口。
2. **agenda_set**：总务委员会决定先讨论“大战略方向”还是“当前危机”。
3. **general_debate**：各议员从思想与利益出发，提出方向；不直接操作游戏。
4. **committee_drafting**：形成 2–3 个战略选项；标注成本、风险、可行性。
5. **executive/final vote**：若危机，执行轨道快速表决；否则 Assembly 建议。
6. **user_decision**：用户选择并执行；议会不直接点击游戏按钮。
7. **request for information**：若情报不足，任何议员可提“请求情报”动议，要求 Lead 定义接口/补充数据；通过后 Lead 必须响应。

---

## 十二、协议数据模型（草案）

### 12.1 核心对象

```text
MeetingProtocol
  tracks: AssemblyTrack | ExecutiveTrack | ConstitutionalTrack
  motions: MotionSet
  voting: VotingRules
  minutes: MinutesPolicy
  timebox: TimeboxPolicy

SessionBrief
  protocol: MeetingProtocol
  track: assembly | executive | constitutional
  agenda_type: open | decision | meta
  current_rules: ...
  world_state: ...
  assignments: ...
  user_authority: ...

Motion
  id, type, actor, target, text, stage, status, created_at

DraftResolution
  id, title, version, clauses[], sponsors[], committee, status, hash

Amendment
  id, target, base_version, operation(add/delete/replace), clause, text, reason, status

Vote
  id, target, version_hash, method, threshold, quorum, choices[], result, vetoes[]

Minutes
  events[] (append-only), decisions[], dissents[], recusals[], user_decision
```

### 12.2 协议配置草案

```yaml
protocol:
  id: un_like_v1
  assembly:
    seats: all
    open_quorum: one_third
    decision_quorum: majority
    default_threshold: simple_majority
    important_threshold: two_thirds
    abstention_counts: false
    tie: revote_then_reject
    motions: [point_of_order, suspend, adjourn, adjourn_debate, close_debate,
              refer, divide, amend, withdraw, reconsider, request_info, recusal]
  executive:
    seats: 15
    permanent_members: 5
    quorum: 9
    procedural_threshold: 9
    substantive_threshold: 9
    veto: true
    veto_scope: substantive_only
    abstention_is_veto: false
  constitutional:
    threshold: two_thirds_all
    require_all_permanent: true
    user_approval: true
  user:
    default_binding: false
    can_veto: true
    can_return: true
    can_convene_emergency: true
    can_override_veto: false   # 可选开启，需 2/3 + 用户
  timebox:
    speaking_limit: 350
    max_rounds: 3
    max_total_minutes: 60
```

---

## 十三、与现有代码的衔接

现有 `council` 已有：

- `PersonaCard` / `SessionBrief` / `PositionBrief`；
- `session compile` 生成当前阶段的运行时提示词；
- 程序角色（议长/书记/事实核查）。

建议新增：

```text
council/meeting/
├── protocol.py        # MeetingProtocol / Track / MotionSet
├── state_machine.py   # 阶段与合法转换
├── motions.py         # 动议校验与优先级
├── voting.py          # 法定人数/门槛/平票/否决
├── minutes.py         # append-only 纪要
├── engine.py          # 推进会议、分发提示词、收集动作
└── render.py          # 会议纪要/决定简报
```

Agent 接口只允许结构化动作：

```json
{"action": "move", "motion": "close_debate", "reason": "..."}
{"action": "amend", "target": "draft-1", "clause": "3", "operation": "replace", "text": "..."}
{"action": "vote", "choice": "aye", "rationale": "..."}
{"action": "point_of_order", "text": "..."}
```

引擎拒绝非法动作，并记录拒绝原因；模型不能直接改状态。

---

## 十四、实现计划

### Phase 1：大会轨道（2–3 天）

- 协议 schema + 状态机。
- 动议：程序问题、暂停/休会、暂停/终止辩论、交付委员会、修正、分段、重新审议。
- 表决：法定人数、简单多数、2/3、弃权、平票、唱名。
- 纪要：append-only JSONL + Markdown。
- 验收：一个“普通议案”从头到尾跑通；非法动议被拒；票数可复算。

### Phase 2：执行轨道（2–3 天）

- 15 席/5 常任配置；9 票门槛；程序/实质区分。
- 否决 + 否决后审查 + 紧急会议。
- 验收：否决触发复审；弃权不阻断；程序动议不可否决。

### Phase 3：宪制轨道 + 用户御准（2–3 天）

- 2/3 全体 + 全体常任 + 用户批准。
- 席位扩展（执行推荐 + 大会 2/3 + 用户）。
- 用户决定包：批准/否决/退回、少数派报告、利益冲突披露。
- 验收：“议会改革”端到端跑通。

### Phase 4：游戏/情景适配 + UI（可选）

- `world_state` 具体 schema。
- 游戏动作映射。
- 会议 UI：议程、发言、动议、投票板、纪要。

---

## 十五、风险与缓解

| 风险 | 表现 | 缓解 |
|---|---|---|
| 否决滥用 | 少数派永久锁死 | 否决后强制审查；2/3 覆盖可选；用户裁决；日落条款 |
| 程序操纵 | 用动议拖垮会议 | 动议优先级、时限、终止辩论、议长裁决可上诉 |
| Agent 合谋 | 互相赞成、绕过审议 | 独立 PositionBrief、记名投票、事实核查、少数派报告 |
| 法定人数不足 | 会议无法决策 | 自动休会/召回/降级为建议 |
| 无限辩论 | token/时间爆炸 | 硬性时间盒、轮次上限、终止辩论 |
| 文本漂移 | 投票对象与草案不一致 | 版本哈希、修正案补丁、最终文本锁定 |
| 用户负担 | 输出太长 | 1 页决策简报 + 少数派报告 + 明确选项 |
| 宪制僵局 | 常任成员否决自身改革 | 审查会议路径、用户裁决、记录制度危机 |
| 角色冲突 | persona 与程序角色冲突 | 程序角色独立、议长中立、利益冲突披露 |
| 可复现性 | 结果无法解释 | 全量纪要、票数、版本、裁决、用户决定 |

---

## 十六、需要你拍板的关键选择

1. **单轨还是双轨？**  
   推荐：双轨，但 Phase 1 只做 Assembly；Executive 第二阶段再加。

2. **常任成员怎么定？**  
   推荐：配置 5 个席位（可以是 persona、faction 或用户指定），不硬编码历史人物；示例先用 3 个 persona 跑通。

3. **执行轨道的结果是否绑定？**  
   推荐：默认建议；只有用户显式 `binding: true` 才绑定。

4. **否决能否被覆盖？**  
   推荐：默认不能；可选开启“Assembly 2/3 全体 + 用户批准”覆盖，并记录为例外。

5. **委员会数量？**  
   推荐：MVP 先 3 个（安全与制度、经济与预算、社会与法律）；稳定后扩到 6 个。

6. **闭门磋商要不要？**  
   推荐：要，但只记录摘要；正式表决和最终文本必须公开记录。

7. **会议规模/预算？**  
   推荐：Assembly 9–15 人，Executive 9–15 人，单场 60 分钟内，3 轮以内；可配置。

8. **游戏 `world_state` 现在做多深？**  
   推荐：先保留接口和“请求情报”动议；等确定第一个游戏再细化 schema。

---

## 十七、参考来源

- 《联合国宪章》全文：<https://www.un.org/en/about-us/un-charter/full-text>
  - 第 9、10–17、18 条（联大）；第 23–27、31–32 条（安理会）；第 108–109 条（修正）。
- 联合国大会议事规则（A/520/Rev.21）：
  - 总入口：<https://www.un.org/en/ga/about/ropga/>
  - 议程：<https://www.un.org/en/ga/about/ropga/agenda.shtml>
  - 总务委员会：<https://www.un.org/en/ga/about/ropga/general-committee.shtml>
  - 全体会议与表决：<https://www.un.org/en/ga/about/ropga/plenary.shtml>
  - 委员会：<https://www.un.org/en/ga/about/ropga/committees.shtml>
  - 新成员准入：<https://www.un.org/en/ga/about/ropga/admission.shtml>
- 联大主要委员会：<https://www.un.org/en/ga/maincommittees/index.shtml>
- 安理会暂行议事规则（S/96/Rev.7）：<https://undocs.org/en/S/96/Rev.7>
  - 表决章：<https://main.un.org/securitycouncil/en/content/rop/chapter-7>
- 安理会表决制度：<https://main.un.org/securitycouncil/en/content/voting-system>
- 安理会工作方法（Note 507 等）：<https://main.un.org/securitycouncil/en/content/working-methods>
- 联合一致共策和平（377 A(V)）：<https://ask.un.org/faq/177134>；决议文本：<https://undocs.org/en/A/RES/377(V)>
- 否决权倡议（76/262）：<https://assemblyforpeace.unu.edu/summaries/veto-initiative/>；决议：<https://undocs.org/en/A/RES/76/262>
- 宪章修正（第 108–109 条）：<https://www.un.org/en/about-us/un-charter/chapter-18>

> 说明：以上为对联合国公开规则的研究与改编建议，不构成对《联合国宪章》或议事规则的法律解释。Council 的规则是独立设计，联合国材料只作为制度灵感。
