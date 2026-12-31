# 模块化议会结构：先内核，后组装

> 结论：**先做最小、可组合的议会内核；具体结构（如联合国式双轨）先做成预置；
> 用户提出新结构或议会通过结构改革时，由 Lead 选择模块、组装、校验、diff，
> 再交用户批准。**

---

## 一、为什么不是一开始就写死“联合国议会”

如果把“15 席、5 常任、9 票、否决权、六个委员会”直接写进引擎，会带来三个问题：

1. **换结构就要改代码**：用户想试“单一议会”“委员会制”“常任理事会”“游戏阵营议会”时，无法复用。
2. **规则耦合**：否决权、门槛、席位、动议、阶段互相依赖，改一个会破坏另一个。
3. **不可审计**：结构变化散落在 prompt 或代码里，无法回答“这次会议为什么是 15 席”。

所以先拆成模块：

```text
Seat / Role / Motion / Stage / Chamber / Track / Preset
```

再由 Lead 组装成 `ParliamentConfig`。

---

## 二、模块清单

### 1. 席位模块（Seat）

- `all_members`：所有议员。
- `fixed_9` / `fixed_15`：固定席位。
- `executive_15_5`：15 席，5 常任 + 10 选举。
- `committee_9`：9 席工作委员会。

席位模块只描述“有多少人、多少常任/选举/观察员”，不描述具体是谁。

### 2. 角色模块（Role）

- `member` / `speaker` / `president` / `clerk` / `fact_checker`
- `pen_holder` / `chair` / `rapporteur` / `permanent_member` / `observer`

角色模块只描述职责、是否中立、是否有表决权。具体 persona 在会议阶段绑定。

### 3. 动议模块（Motion）

- 程序问题、暂停会议、休会、暂停辩论、终止辩论
- 交付委员会、分段表决、修正、撤回、重新审议
- 请求情报、回避动议、否决

每个动议有类型、优先级、是否可辩论、按程序还是实质门槛表决。

### 4. 阶段模块（Stage）

- 开会、通过议程、一般性辩论、委员会起草、委员会报告
- 全会辩论、修正案表决、最终表决、执行审查、僵局处理
- 用户批准、归档

每个阶段声明允许的动议和时间盒。

### 5. 议事厅模块（Chamber）

- `minimal_plenary`：最小全体会议。
- `assembly`：大会。
- `committee_general`：工作委员会。
- `executive`：执行委员会（带否决）。
- `constitutional`：宪制会议（2/3 + 常任同意 + 用户）。
- `standing_council`：常任理事会（9 席）。

### 6. 轨道模块（Track）

- `minimal_track`：open/decision/emergency → plenary。
- `assembly_track`：open/decision → assembly。
- `committee_track`：open/decision → committee → assembly。
- `executive_track`：emergency → executive → assembly。
- `constitutional_track`：meta → assembly → constitutional。

轨道只负责“什么议程走哪些厅、是否需要用户批准”。

### 7. 预置模板（Preset）

- `minimal`：一个全体会议。
- `committee`：委员会 + 大会。
- `un_like`：大会 + 执行委员会 + 宪制会议。
- `un_like_reform`：在 `un_like` 上增加常任理事会。

预置只是“参考装配”，不是硬编码。

---

## 三、Lead 的组装输入：ParliamentRequest

```yaml
id: un-like-001
name: 联合国式双轨议会
preset: un_like
chambers:
  - module: assembly
  - module: executive
  - module: constitutional
tracks:
  - module: assembly_track
  - module: executive_track
  - module: constitutional_track
provenance:
  source: user_request
  request_id: un-like-001
  resolution_id: ""
  authorized_by: ""
  user_approved: false
```

- `preset`：基础模板。
- `chambers` / `tracks`：完整替换或追加模块；用于用户指定结构。
- `overrides`：覆盖模块参数，如席位、门槛、否决、角色。
- `provenance`：记录来源（用户请求 / 议会决议 / 预置）和批准状态。

---

## 四、结构变化：Lead 按决议组装

### 路径 A：用户要求“像联合国”

1. 用户提出要求。
2. Lead 选择 `un_like` 预置，或自己组合模块。
3. `parliament assemble` 生成 `ParliamentConfig`。
4. `parliament show` / `validate` 给用户看结构。
5. 用户批准后，会议引擎使用该配置。

### 路径 B：议会决定改变自身结构

1. 议会通过结构改革决议（如“设立常任理事会”）。
2. Lead 把决议翻译成新的 `ParliamentRequest`，写清 `provenance.source: parliament_resolution`、`request_id`、`resolution_id`、`authorized_by`、`based_on_version`、`user_approved`。
3. `parliament assemble --base old.yaml` 生成新配置 + diff。
4. 用户复核 diff；涉及席位/否决/规则的修改必须用户批准。
5. 新版本保存，下一次会议生效。

示例：

```powershell
python -m council parliament assemble `
  --request configs/parliament_requests/un_like_reform.yaml `
  --out parliaments/un_like_reform.yaml `
  --base parliaments/un_like.yaml
```

输出会显示：

- 新增 `chambers[standing_council]`；
- 宪制轨道从 `assembly → constitutional` 变为 `assembly → standing_council → constitutional`；
- provenance 从 `user_request` 变为 `parliament_resolution`；
- 所有差异写入 `.diff.md`。

---

## 五、防呆与审计

1. **不能静默改结构**：Lead 必须产出 `ParliamentRequest` + `provenance`；结构变化有 request 可查。
2. **不能跳过校验**：`assemble` 会检查席位、门槛、否决 holders、轨道引用、角色表决权、阶段动议。
3. **不能跳过用户**：涉及规则/席位/否决权的结构变化，`user_approved` 必须为真；用户可看 diff。
4. **版本化**：每次组装有 id/version；旧配置可保留，支持回滚。
5. **可 diff**：`parliament diff` 直接比较两份配置；结构变化不是黑箱。
6. **程序与人物分离**：结构只描述席位/角色/规则；persona 只提供思想，不决定议会结构。

---

## 六、下一步

- 把 `ParliamentConfig` 接入会议引擎：状态机读取 chamber/track/stage/motion。
- 用 `minimal` 跑通“开会 → 辩论 → 修正 → 表决 → 用户批准”。
- 用 `un_like` 跑通“大会 + 执行委员会 + 否决 + 用户”。
- 用 `un_like_reform` 跑通“议会决议 → Lead 重组 → diff → 用户批准”。
