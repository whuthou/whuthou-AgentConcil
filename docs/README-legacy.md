# Council — 议会式多 Agent（人物内核 + 会议简报）

这个项目在做的不是“给每个议题写一张角色卡”，而是：

> **先有承载思想的 Agent 作为议员，再有议题和背景给 Agent 发挥。**

人物是长期、无议题的 **Persona Kernel（人物内核）**；议题、规则、世界状态在开会时通过 **Session Brief（会议简报）** 注入；每位议员在运行时先输出 **Position Brief（立场简报）**，再参与辩论、修正和表决。

这样，议会才能处理开放/抽象议程（如“议会改革”），也能处理给定情景的决策（如游戏《群星》《钢铁雄心 4》）。

---

## 一、三层模型

```text
Persona Kernel（人物内核，长期）
  ├─ 身份、时代、来源正典
  ├─ 世界观、决策启发式、修辞
  ├─ 内在张力、盲点、时代视界
  └─ 薄红线、保真度、免责声明
            +
Session Brief（会议简报，临时）
  ├─ 议题/背景/议程类型（open / decision / meta）
  ├─ 现行规则、选项、决策标准
  ├─ 世界状态（游戏/情景）
  └─ 席位、表决规则、用户权力
            ↓ compile
Runtime Prompt（运行时提示词）
            ↓
Position Brief（每位议员对当前议题的立场，运行时生成）
            ↓
提案 → 辩论 → 修正 → 表决 → 用户裁决
```

**人物卡不再存固定的十个议题坐标。** 它存的是“这个人会怎么想问题”：价值排序、决策问题、证据偏好、时代局限与内在矛盾。

---

## 二、快速开始

```powershell
$env:PYTHONIOENCODING='utf-8'

# 1. 查看人物内核
python -m council persona list
python -m council persona show --id lincoln
python -m council persona validate

# 2. 校验会议简报
python -m council session validate --brief configs/session_parliament_reform.yaml

# 3. 编译本场运行时提示词
python -m council session compile --brief configs/session_parliament_reform.yaml --out sessions/reform
```

生成目录：

```text
sessions/reform/
├── session.json                # 会议简报
├── roster.md                   # 议员名册
├── validation.md               # 校验报告
├── position_brief.schema.json  # 运行时立场 JSON Schema
└── prompts/
    ├── speaker.txt
    ├── hamilton.txt
    ├── lincoln.txt
    ├── mandela.txt
    └── fact_checker.txt
```

`prompts/*.txt` 就是可以直接注入 Agent 的 system prompt。  
示例议题是“议会改革”：设立常任理事、启用一票否决、扩充议员席位；这些规则修改最终都需要用户批准。

---

## 三、人物研究流程：Lead 发模板，子 agent 自主研究

### 1. 写一个人物请求

`configs/persona_requests/lincoln.yaml`：

```yaml
persona_id: lincoln
name: 亚伯拉罕·林肯
period: 1858-1865
scope: 政治思想、宪政观、联邦观、废奴立场、修辞风格
focus_questions:
  - 他如何理解联邦与州权的边界？
  - 他如何处理废奴原则与宪法约束之间的冲突？
priority: deep
```

### 2. 生成研究模板

```powershell
python -m council persona spec `
  --request configs/persona_requests/lincoln.yaml `
  --out research/specs/lincoln.yaml
```

模板只包含**研究要求**：研究问题、来源要求、保真规则、免责声明、输出 schema。  
Lead 把模板发给子 agent（可以用 Agent Teams、subagent 或 workflow 并行分发）。

子 agent 的返回格式可以用 JSON Schema 约束：

```powershell
python -m council persona dossier-schema --out research/schemas/persona_dossier.schema.json
```

### 3. 子 agent 返回研究档案

子 agent 用 `web_search` / `web_fetch` / 自身知识研究人物，返回 `PersonaDossier`：

- 来源正典（一手/二手/批评性，带 id、URL、可靠性）
- 关键引文（必须绑定 source id 和上下文）
- 世界观、决策启发式、修辞、张力、盲点、时代视界
- 每条判断标注 `documented / inferred / contested / unknown`
- 待决问题（`open_questions`）

### 4. Lead 校验并合并

```powershell
python -m council persona merge `
  --spec research/specs/lincoln.yaml `
  --dossier research/dossiers/lincoln.yaml `
  --out research/merged/lincoln.yaml
```

合并结果先写到 `research/merged/`，人工复核后再放进 `council/data/personas/`。

合并时会检查：

- 来源 id 是否重复、是否被引用到不存在的来源；
- `documented` 信念是否有来源；
- 一手/二手/批评性来源数量；
- 核心价值、决策问题、时代视界是否缺失；
- 是否仍有 `needs_user` 标记或待决问题。

有问题时返回非零退出码，不生成人物卡。  
**不确定的地方（资料冲突、关键经历缺失、涉及在世人物）应当停下来问用户。**

### 5. 研究质量规则

- 区分 `documented / inferred / contested / unknown`，不要把所有推断写成史实。
- 直接引文必须绑定 `source_id` 与上下文；禁止编造引文。
- 至少一个批评性/争议性视角，避免把人物写成偶像。
- 明确 `era_horizon`：他不可能知道哪些后来发生的事。
- 对现代议题只能做类比推断，并在输出中标出来。

---

## 四、人物库

当前示例人物内核：

| id | 人物 | 来源数 | 置信度 |
|---|---|---:|---|
| `hamilton` | 亚历山大·汉密尔顿 | 6 | medium |
| `lincoln` | 亚伯拉罕·林肯 | 7 | high |
| `mandela` | 纳尔逊·曼德拉 | 6 | high |

它们都是 `mode: curated`：由人工整理来源与判断。  
通过研究流程生成的人物是 `mode: research`，会带 `research_spec_id` 与 `open_questions`。

人物卡文件在 `council/data/personas/*.yaml`。  
每个人物都有：身份、来源正典、关键引文、世界观、决策启发式、修辞、张力、盲点、时代视界、薄红线、保真度、免责声明。

查看渲染效果：

```powershell
python -m council persona show --id lincoln
python -m council persona export --out personas
```

---

## 五、会议简报

`configs/session_parliament_reform.yaml` 关键字段：

```yaml
id: reform-001
agenda_type: meta          # open / decision / meta
topic: "议会改革：是否设立常任理事、启用一票否决、扩充议员席位？"
background: ...
current_rules: {...}
options: [...]
decision_criteria: [...]
rules:
  seats: 3
  quorum: 3
  threshold: 0.6667
  rounds: 3
  speaking_limit: 350
  user_approval: true
  meta_threshold: 0.75
  recusal_policy: agents_decide
assignments:
  - role: speaker
    procedural: speaker
  - role: member
    persona: hamilton
  - role: member
    persona: lincoln
  - role: member
    persona: mandela
  - role: fact_checker
    procedural: fact_checker
user_authority: [...]
deliverables: [...]
```

- `agenda_type: open`：开放议程，先提出问题和选项，不预设二选一。
- `agenda_type: decision`：在给定选项/情景中做选择。
- `agenda_type: meta`：元议程，涉及议会自身规则；规则修改需用户批准。
- `world_state`：游戏/情景决策时填游戏、阵营、资源、可用行动、情报缺口。
- `recusal_policy: agents_decide`：不强制回避；议员自行决定是否披露/回避，议会也可以表决要求回避或废除回避。

### 程序角色

`council/data/procedural/roles.yaml` 定义议长、书记、事实核查、魔鬼代言人、专家。  
程序角色不是人物，不携带个人政治思想；议长/书记/事实核查默认中立、无表决权。

---

## 六、运行时立场：Position Brief

每份编译出的提示词都要求 Agent 先输出 `PositionBrief`：

```json
{
  "persona_id": "lincoln",
  "session_id": "reform-001",
  "issue_framing": "我如何理解这个问题",
  "stakes": ["哪些价值/利益受影响"],
  "principles": ["适用原则/先例"],
  "provisional_position": "初步立场",
  "confidence": 0.6,
  "evidence": [
    {"claim": "……", "source": "s1", "quote": "……", "fidelity": "documented"}
  ],
  "uncertainties": ["……"],
  "what_would_change_my_mind": ["……"],
  "fidelity_flags": ["……"]
}
```

这样，人物卡负责“怎么想”，Position Brief 负责“这次怎么判断”。  
辩论、修正、投票都应基于 Position Brief，而不是让模型复述角色卡里的固定立场。

---

## 七、常用命令

### 人物内核

```powershell
python -m council persona list
python -m council persona show --id lincoln
python -m council persona validate
python -m council persona export --out personas
python -m council persona spec --request configs/persona_requests/lincoln.yaml --out research/specs/lincoln.yaml
python -m council persona merge --spec research/specs/lincoln.yaml --dossier research/dossiers/lincoln.yaml --out research/merged/lincoln.yaml
```

### 会议

```powershell
python -m council session validate --brief configs/session_parliament_reform.yaml
python -m council session compile --brief configs/session_parliament_reform.yaml --out sessions/reform
```

### 旧版（v0.1）角色卡

旧版“会议角色卡”仍然保留，用于快速演示和 39 个内置原型：

```powershell
python -m council list-archetypes
python -m council build --config configs/historical_council.yaml --out cards/historical
python -m council show --config configs/historical_council.yaml --id hamilton
```

但新流程建议使用 `persona` + `session`：人物先于议题，立场运行时生成。

---

## 八、会议流程方案

会议流程（联大轨道 / 安理会式执行轨道 / 宪制轨道 / 用户御准）的设计见：

- [docs/meeting-flow-proposal.md](docs/meeting-flow-proposal.md)

---

## 九、模块化议会结构（已实现）

先搭最小内核，再由 Lead 按需组装：

> 设计说明见 [docs/modular-parliament.md](docs/modular-parliament.md)。  
> 插件化方案见 [docs/pluginization-plan.md](docs/pluginization-plan.md)。

```text
Seat / Role / Motion / Stage / Chamber / Track / Preset
        ↓ Lead 选择模块 + 覆盖参数
ParliamentRequest
        ↓ assemble + validate
ParliamentConfig（可保存、可 diff、可版本化）
```

### 可用模块

```powershell
python -m council parliament presets
python -m council parliament modules
```

预置模板：

- `minimal`：一个全体会议、简单多数、最小动议集。
- `committee`：工作委员会 + 大会。
- `un_like`：大会 + 执行委员会 + 宪制会议；执行轨道带否决。
- `un_like_reform`：在 `un_like` 上增加常任理事会，演示“议会决议后重新组装”。

### 组装与查看

```powershell
python -m council parliament assemble `
  --request configs/parliament_requests/un_like.yaml `
  --out parliaments/un_like.yaml

python -m council parliament validate --config parliaments/un_like.yaml
python -m council parliament show --config parliaments/un_like.yaml
```

### 结构变化：Lead 如何按决议组装

1. 用户提出结构要求（如“像联合国”），或议会通过结构改革决议。
2. Lead 写一份 `ParliamentRequest`：选择模块、覆盖席位/门槛/否决/轨道，并记录 `provenance`。
3. 运行 `assemble`，同时用 `--base` 输出与旧结构的差异。
4. 用户复核 diff；涉及规则/席位/否决权的修改必须有用户批准。
5. 新配置版本化保存，下一次会议使用新结构。

```powershell
python -m council parliament assemble `
  --request configs/parliament_requests/un_like_reform.yaml `
  --out parliaments/un_like_reform.yaml `
  --base parliaments/un_like.yaml
```

`provenance.source` 区分 `preset` / `user_request` / `parliament_resolution`；结构变化还会记录 `resolution_id`、`authorized_by`、`based_on_version`、`user_approved`。Lead 不能静默改变结构，所有变化都留下 request、diff 和批准记录。

### 插件系统（Phase 0/1/2/3 已实现）

数据插件通过 `council.plugin.yaml` 声明，注册表自动发现 `council/plugins/`、工作区 `plugins/` 与 `.council/plugins/`：

```powershell
python -m council plugin list
python -m council plugin validate
python -m council plugin path --kind parliament --name minimal
python -m council plugin path --kind scenario --name minimal_agent_demo
python -m council plugin lock --out council.lock.yaml
python -m council plugin verify --lock council.lock.yaml
```

内置数据包：

- `council.persona.founding`：汉密尔顿 / 林肯 / 曼德拉；
- `council.persona.procedural`：议长 / 书记 / 事实核查 / 魔鬼代言人 / 专家；
- `council.parliament.official`：`minimal`、`committee`、`executive_micro`、`un_like` 等；
- `council.scenario.official`：`minimal_agent_demo`、`un_like_micro_demo` 等场景。

内置代码插件：

- `council.backend.deepseek`：DeepSeek Agent 后端；
- `council.backend.scripted`：测试/回放用 callable 后端；
- `council.policy.default`：默认计票策略；
- `council.renderer.markdown`：Markdown 纪要渲染器。

`meeting auto` / `auto-track` 现在通过插件运行时解析后端、策略和渲染器：

```powershell
python -m council meeting auto `
  --scenario minimal_agent_demo `
  --out runs/minimal_auto `
  --backend deepseek `
  --tally-policy default `
  --renderer markdown
```

工作区/已安装代码插件默认禁用；显式 `--allow-code` 才会加载。`meeting` 命令也接受场景包名，例如 `--scenario minimal_agent_demo`。

插件契约在 [council/contracts.py](council/contracts.py)，运行时在 [council/plugin_runtime.py](council/plugin_runtime.py)。完整方案见 [docs/pluginization-plan.md](docs/pluginization-plan.md)。

### DSH Host + Client 插件（Phase 3/4 已实现）

包：[packages/council-dsh/](packages/council-dsh/)，已通过 `plugin_manager install_bundle` 安装，`application: applied`。

提供工具：

```text
council_meeting_create    创建 run
council_meeting_start     后台启动 run
council_meeting_status    查询阶段/票数/草案
council_meeting_minutes   读取纪要
council_meeting_list      列出 runs
council_meeting_decide    用户裁决（先请求 approval，Agent 不能自行批准）
```

Host 工具不复制会议状态机，而是调用 Python sidecar：

```powershell
python -m council.bridge create --scenario minimal_agent_demo --out runs/dsh_test --backend scripted
python -m council.bridge start --run runs/dsh_test
python -m council.bridge status --run runs/dsh_test
python -m council.bridge minutes --run runs/dsh_test
python -m council.bridge decide --run runs/dsh_test --decision approve --reason "同意"
```

DSH 内已实际验证：

- `council_meeting_create` → `council_meeting_start` → `council_meeting_status` 跑到 `awaiting_user`；
- `council_meeting_minutes` 返回 Markdown 纪要；
- `council_meeting_list` 列出 single/multi run；
- `council_meeting_decide` 在无用户批准时被拒绝（`用户未批准 Council 决定：rejected`），会议保持 `awaiting_user`；
- 跨厅场景 `un_like_micro_demo` 也通过 DSH 工具跑到两厅 `awaiting_user`。

Client 面板：

- 侧栏 `sidebar.panellist` 新增 `Council` 图标；
- 中央 `main` 注册 key `council` 面板；
- 面板通过 `/council-api/*` 读取 list/status/inspect/minutes；
- 支持创建、启动、查看阶段/票数/草案/时间线/跨厅列表；
- 支持删除 run（`DELETE /council-api/delete` → `council.bridge delete`）；
- 切换会议时用 AbortController 取消旧 inspect；列表 3s 轮询，inspect 只返回最近 80 条事件；
- `approve / reject / return` 按钮带 `x-council-user-action: 1`，Host 路由拒绝无此头的决定。

修复：跨厅 `inspect` 不再对 `ChamberRunSummary` 做下标访问，解决面板顶部的 `'ChamberRunSummary' object is not subscriptable`。

安装/更新 Client 后需要刷新页面；面板已在 GUI 中确认出现。

### 模式一：参谋圆桌（已实现）

新增 DSH 工具 `council_advise`，用于主 Agent 在重要/抽象决策时调用参谋团：

```text
3 位参谋独立判断
  → 1 名独立 fact_checker 核查关键 claim
  → 核查报告回灌参谋修正
  → 中立主席综合
  → recommendation / dissents / assumptions / unknowns / risks / evidence_gaps
```

特点：

- 参谋只提供建议，不替代主 Agent 决定；
- fact_checker 独立，不参与最终建议；
- 明确区分 `supported / unsupported / contested / unknown`；
- 支持外部证据包：主 Agent 先 `web_search`/`read`，把材料放入 `evidence`；
  fact_checker 会引用 `E1/E2…`，并在每条核查结果中写 `evidence_ids`；
- 结果结构化，可直接进入主 Agent 上下文；
- 一次约 8 次模型调用，适合高价值决策，不适合每个小问题。

实现：

- [council/advisory.py](council/advisory.py)
- [council/advisory_schema.py](council/advisory_schema.py)
- `python -m council.bridge advise --request-file ...`
- DSH 工具 `council_advise`（支持 `evidence` 参数）

使用建议：

- 先由主 Agent 调用 `web_search`/`read` 收集证据，再调用 `council_advise`；
- 证据必须包含 `snippet`，建议附 `title`/`url`；
- 没有证据时，事实核查员仍会标 `unknown/contested`，不会编造来源；
- 议会结果只作为建议，最终决定与行动仍由主 Agent/用户负责。

5 个自选场景的对照评估见 [docs/advisory-evaluation.md](docs/advisory-evaluation.md)。  
结论摘要：5 个场景中 4 个方向与单 Agent 一致、1 个更保守；15/15 参谋在核查后修正；但基线 claims 被标 unsupported/contested 的比例约 19%，参谋约 17%，**不能声称多 Agent 降低了幻觉率**；主要收益是显式暴露错误、假设、未知和证据缺口。

盲评见 [docs/advisory-blind-eval.md](docs/advisory-blind-eval.md)：5/5 场景 advisory 胜；但评审模型与生成模型同为 DeepSeek，只是去掉了来源标签，存在同源偏好，不能当作独立证明。

模式二（最小议会跑“优化议会结构”）的可行性与方案见 [docs/mode2-minimal-meta-plan.md](docs/mode2-minimal-meta-plan.md)。  
`StructuralResolution` + `ResolutionExecutor` 已实现；CLI：

```powershell
python -m council structural validate --resolution-file ... --parliament ...
python -m council structural apply --resolution-file ... --parliament ... --out ... --user-approved
```

结构变更必须 `--user-approved`，不能自动生效。

自动链路已接通：

```text
meta 会议完成/通过
  → 自动抽取 StructuralResolution
  → 生成 diff
  → 面板“结构变更”→ 批准并应用 / 拒绝
```

Host API：`POST /council-api/structural/extract`、`POST /council-api/structural/apply`（后者必须带用户动作头）。

### 议题简报（MeetingBrief）

面板「创建会议」新增可展开的「议题简报」：

- `议题 topic`：留空则沿用模板剧本；填写后覆盖模板 topic；
- `背景 background`；
- `议会工作方向 direction`；
- `你的初步意见 position`；
- `约束 constraints` / `红线 red_lines`（换行或分号分隔）；
- `初始草案 draft`：每行一条；留空则按 Brief 生成占位草案。

创建时：

```text
MeetingBrief
  → apply_brief(template, brief)
  → runs/<runId>/scenario.yaml
  → MeetingScenario / MultiChamberScenario
```

`run.json` 记录 `topic`、`draft_source`（`template` / `user_draft` / `brief_fallback`）和完整 `brief`。  
当前「自动起草」是确定性占位草案；Lead LLM 起草尚是下一步。

API：

```text
POST /council-api/create
{
  "runId": "...",
  "scenario": "minimal_agent_demo",   // 结构模板
  "brief": {
    "topic": "...",
    "background": "...",
    "direction": "...",
    "position": "...",
    "draft": "第一条 ...\n第二条 ..."
  }
}
```

### 完整 15 席 un_like（结构验证）

新增 [un_like_full_demo.yaml](configs/meeting_runs/un_like_full_demo.yaml)：

- 执行委员会 15 席：5 常任 + 10 选举，9 票门槛；
- 大会 15 席；
- 轨道 `executive → assembly`；
- 议题：维和部署授权。

用 scripted 后端完整跑：

```text
执行委员会：15:0，v0，pending_user
大会：接续 v0，15:0，v1，pending_user
最终：phase=awaiting_user
```

跨厅纪要：[runs/un_like_full_scripted/minutes.md](runs/un_like_full_scripted/minutes.md)

`test_full_un_like_15_seats` 覆盖 15 席结构；`test_full_un_like_veto_and_review` 让汉密尔顿以常任身份否决，验证 15 席下的否决 → 大会复审路径。

当前说明：完整 15 席跑的是 scripted 后端，用于验证结构/门槛/跨厅；真实 Agent 的完整 15 席运行尚未跑，微型 3 席已有真实 Agent 记录。

---

## 十、会议引擎 dry run（已实现）

`meeting` 命令读取 `ParliamentConfig` 与场景脚本，运行一次最小会议：

```powershell
python -m council meeting validate --scenario configs/meeting_runs/minimal_demo.yaml
python -m council meeting run --scenario configs/meeting_runs/minimal_demo.yaml --out runs/minimal_demo
python -m council meeting show --state runs/minimal_demo/state.json
```

输出：

```text
runs/minimal_demo/
├── state.json     # 完整会议状态
├── events.jsonl   # append-only 事件流
└── minutes.md     # 会议纪要
```

当前最小引擎支持：

- 阶段推进：开会 → 议程 → 一般性辩论 → 全会辩论 → 修正案表决 → 最终表决 → 归档。
- 法定人数、简单多数、修正案、终止辩论动议、用户批准。
- `minimal_gate.yaml` 停在 `awaiting_user`，可用 `meeting decide` 完成用户裁决：

```powershell
python -m council meeting run --scenario configs/meeting_runs/minimal_gate.yaml --out runs/minimal_gate
python -m council meeting decide --state runs/minimal_gate/state.json --decision approve --reason "同意试点"
```

### Agent 接入（已实现）

两档接入：

1. **成员计划**：`meeting prompt --mode plan` 生成 `MemberPlan`，适合一次拿到发言/修正案/投票立场。
2. **逐阶段动作**：`meeting prompt --mode action` 生成 `ScenarioAction` 提示词，一次只让 Agent 做一个动作；`meeting act` 立即校验并推进。

```powershell
python -m council meeting run --scenario configs/meeting_runs/minimal_agent_demo.yaml --out runs/minimal_stage
python -m council meeting prompt --state runs/minimal_stage/state.json --actor lincoln --mode action
# 把 prompt 发给 subagent/workflow，得到 ScenarioAction JSON 后：
python -m council meeting act --state runs/minimal_stage/state.json --actor lincoln --stdin
```

逐阶段 Agent 版本 `runs/minimal_stage/` 的过程：

- 3 名 agent 议员（林肯 / 汉密尔顿 / 曼德拉）分别发言；
- 第一次终止辩论 3:0 通过；
- 全会辩论中林肯提出“独立第三方评估 + 事前锁定门槛 + 自动退出 + 不自动续期”修正案；
- 第二次终止辩论 1:2 被否；经过程序保证（修正案列为首项逐条表决、曼德拉意见入册）后，第三次以 2:1 通过；
- 修正案 3:0 通过，草案升到 v1；
- 最终表决 2:1 通过，停在 `awaiting_user` 等用户批准。

纪要：[runs/minimal_stage/minutes.md](runs/minimal_stage/minutes.md)

### 自动循环

`meeting auto` 不再由 Lead 手工逐步调用，而是由 Python 调度器自动选择行动者、生成 prompt、调用 Agent、校验动作并推进阶段：

```powershell
python -m council meeting auto `
  --scenario configs/meeting_runs/minimal_agent_demo.yaml `
  --out runs/minimal_auto
```

- 后端默认使用 DeepSeek API（从 DSH 凭证库读取 key，不打印、不落盘）；
- 程序性动作（开会、通过议程、收票）由调度器确定性执行；
- 发言、动议、修正、投票由 Agent 生成；
- 每次 Agent 调用都写入 `runs/minimal_auto/agent_calls.jsonl`。

本次自动跑：**3 名 agent 议员、18 次 Agent 调用、24 个动作**，一次终止辩论 3:0、修正案 3:0、最终草案 3:0，停在 `awaiting_user` 等用户批准。

纪要：[runs/minimal_auto/meeting/minutes.md](runs/minimal_auto/meeting/minutes.md)  
调用日志：[runs/minimal_auto/agent_calls.jsonl](runs/minimal_auto/agent_calls.jsonl)

### 执行轨道自动跑（un_like 单厅）

`executive_micro` 预置：3 席，2 常任 + 1 选举，2 票门槛，实质事项可否决。

```powershell
python -m council meeting auto `
  --scenario configs/meeting_runs/executive_micro_relief.yaml `
  --out runs/executive_micro_relief_auto
```

低争议议题（灾区救援）跑通：第一次终止辩论 1:2 被否，第二次 3:0 通过；修正案 3:0；最终草案 3:0，停在 `awaiting_user`。  
纪要：[runs/executive_micro_relief_auto/meeting/minutes.md](runs/executive_micro_relief_auto/meeting/minutes.md)

高争议议题（维和部署）则触发了自动死锁处理：3 次终止辩论被否后，调度器动议休会；休会动议经过 3 次表决以 3:0 通过，会议以 `rejected` 结束。  
纪要：[runs/executive_micro_auto/meeting/minutes.md](runs/executive_micro_auto/meeting/minutes.md)

否决机制由单元测试验证：`test_automatic_executive_veto` 让一名常任成员对最终草案投反对，引擎记录 `vetoed=True`、`veto_holders`，结果为 `rejected`。

### 跨厅自动跑（un_like：执行委员会 → 大会）

`un_like_micro` 预置：3 席执行委员会 → 大会；同一 persona 可以在两厅担任不同角色。

```powershell
python -m council meeting auto-track `
  --scenario configs/meeting_runs/un_like_micro_demo.yaml `
  --out runs/un_like_micro_auto
```

实际跑通：

- 执行委员会：草案 v1，3:0，`pending_user`；
- 大会：接续 v1，再修正到 v2，3:0，`pending_user`；
- 最终停在 `awaiting_user`，等待用户批准。

跨厅纪要：[runs/un_like_micro_auto/minutes.md](runs/un_like_micro_auto/minutes.md)  
执行委员会纪要：[runs/un_like_micro_auto/executive/meeting/minutes.md](runs/un_like_micro_auto/executive/meeting/minutes.md)  
大会纪要：[runs/un_like_micro_auto/assembly/meeting/minutes.md](runs/un_like_micro_auto/assembly/meeting/minutes.md)

用户最终批准：

```powershell
python -m council meeting decide-track `
  --state runs/un_like_micro_auto/multi_state.json `
  --decision approve `
  --reason "同意救援授权"
```

否决后复审也已接入：如果执行委员会以常任否决结束，调度器不会直接终止，而是把同一草案送交大会复审，并在大会背景中加入“上一厅已否决、本厅为复审”的说明。单元测试 `test_veto_review_goes_to_assembly` 覆盖这条路径。

### 跨厅自动跑（un_like：大会 → 宪制会议）

`un_like_constitutional_micro` 预置：大会 → 3 席宪制会议（2 常任 + 1 选举，2/3 + 常任同意）。

```powershell
python -m council meeting auto-track `
  --scenario configs/meeting_runs/un_like_constitutional_micro.yaml `
  --out runs/un_like_constitutional_auto
```

实际跑通：

- 大会：草案 v1，3:0；
- 宪制会议：接续 v1，再修正到 v2；第一次终止辩论 1:2 未过，第二次 2:1 通过；修正案与最终草案均 3:0；
- 最终停在 `awaiting_user`，等待用户批准。

跨厅纪要：[runs/un_like_constitutional_auto/minutes.md](runs/un_like_constitutional_auto/minutes.md)  
大会纪要：[runs/un_like_constitutional_auto/assembly/meeting/minutes.md](runs/un_like_constitutional_auto/assembly/meeting/minutes.md)  
宪制会议纪要：[runs/un_like_constitutional_auto/constitutional/meeting/minutes.md](runs/un_like_constitutional_auto/constitutional/meeting/minutes.md)

### 真实 Agent 否决 → 大会复审

场景：[un_like_micro_veto_demo3.yaml](configs/meeting_runs/un_like_micro_veto_demo3.yaml)  
议题：是否暂停偿还国债利息，把资金转用于图书馆夜间开放。

真实跑：

```text
执行委员会：0:3，汉密尔顿以常任成员身份否决，结果为 rejected
大会复审：0:3，仍拒绝
最终：phase=completed，outcome=rejected，veto_review=true，veto_holders=[hamilton]
```

跨厅纪要：[runs/un_like_micro_veto3_auto/minutes.md](runs/un_like_micro_veto3_auto/minutes.md)  
执行委员会纪要：[runs/un_like_micro_veto3_auto/executive/meeting/minutes.md](runs/un_like_micro_veto3_auto/executive/meeting/minutes.md)  
大会复审纪要：[runs/un_like_micro_veto3_auto/assembly/meeting/minutes.md](runs/un_like_micro_veto3_auto/assembly/meeting/minutes.md)

同时修正了一个门槛问题：执行微型议会原来用 `custom 0.6667`，导致 2/3 赞成（2:1）被误判为未通过；现已改为 `two_thirds`。这次真实跑中，执行委员会第二次终止辩论 2:1 通过、随后进入最终表决并触发否决。

早先的成员计划版本保留在 [runs/minimal_agent/minutes.md](runs/minimal_agent/minutes.md)。  
当前限制：已跑的是微型轨道（3 席执行/宪制）；完整 15 席/5 常任、9 票门槛、否决后紧急特别会议、`ratification` 阶段的自动推进仍未跑。

---

## 十一、目录结构

```text
council/
├── persona_schema.py     # Persona / Session / PositionBrief 数据模型
├── persona_registry.py   # 人物库、程序角色、会议简报加载
├── persona_research.py   # 研究模板、档案校验、合并
├── persona_compiler.py   # 人物 + 会议 -> 运行时提示词
├── persona_render.py     # 人物卡 / 会话包渲染
├── parliament_schema.py  # 议会结构模型（Chamber/Seat/Vote/Track）
├── parliament_modules.py # 可复用模块与预置模板
├── parliament_assembler.py # Lead 组装、校验、diff
├── parliament_render.py  # 议会结构 Markdown / diff 渲染
├── meeting_schema.py     # 会议状态、动作、表决、纪要模型
├── meeting_engine.py     # 状态机、动议、计票、用户批准
├── tally.py              # 默认计票策略（policy 插件内置实现）
├── meeting_minutes.py    # 纪要渲染与 run 目录写入
├── meeting_agent.py      # Agent 提示词、MemberPlan 解析
├── meeting_runner.py     # 自动循环调度器 + backend/policy/renderer 注入
├── multi_chamber_runner.py # 跨厅调度：Track 的 chamber 序列
├── bridge.py             # DSH Host sidecar：create/start/status/decide
├── plugin_manifest.py    # council.plugin.yaml 解析/校验
├── plugin_registry.py    # 插件发现、数据解析、锁文件
├── plugin_runtime.py     # 代码插件激活与依赖注入
├── contracts.py          # AgentBackend / TallyPolicy / Renderer 契约
├── plugin_impls/         # 内置代码插件实现
├── schema.py             # 旧版角色卡模型（兼容）
├── composer.py           # 旧版角色卡生成（兼容）
├── registry.py           # 旧版原型库
├── cli.py                # 命令行
├── data/
│   ├── personas/         # 人物内核
│   ├── procedural/       # 程序角色
│   ├── archetypes.yaml   # 旧版快捷原型
│   ├── historical.yaml   # 旧版历史人物
│   ├── parties.yaml      # 旧版党派
│   └── expansion/        # 旧版议席扩展规则
├── plugins/              # 内置插件包（数据 + 代码）
│   ├── persona-founding/
│   ├── persona-procedural/
│   ├── parliament-official/
│   ├── scenario-official/
│   ├── backend-deepseek/
│   ├── backend-scripted/
│   ├── policy-default/
│   └── renderer-markdown/
└── templates/            # Markdown 模板

configs/
├── persona_requests/     # 人物研究请求
├── parliament_requests/  # 议会组装请求
├── meeting_runs/         # 会议 dry run 场景
├── session_parliament_reform.yaml
├── historical_council.yaml
├── us_parties_council.yaml
└── custom_council.yaml

research/
├── specs/                # 生成的研究模板
├── schemas/              # PersonaDossier JSON Schema
└── dossiers/             # 子 agent 返回的研究档案（可自行创建）

sessions/reform/          # 编译后的会议包
parliaments/              # 组装后的议会结构配置
packages/council-dsh/     # DSH Host 插件（tools + sidecar bridge）
runs/                     # 会议 dry run 输出（state/events/minutes）
cards/                    # 旧版角色卡示例
docs/                     # 设计文档（会议流程方案等）
tests/                    # unittest
```

---

## 十二、运行测试

```powershell
python -m unittest discover -s tests -v
```

测试覆盖：

- 人物库加载与保真度校验；
- 研究模板生成；
- 研究档案合并、未知来源拒绝；
- 会议简报编译、程序角色中立性；
- 模块化议会组装、预置模板、结构 diff；
- 会议状态机、动议、计票、纪要、用户批准；
- Agent prompt / MemberPlan / `meeting act` 接入；
- 自动循环调度器（minimal + 执行轨道单厅 + 跨厅）；
- 执行轨道否决、死锁处理、executive → assembly 复审；
- 大会 → 宪制会议（2/3 + 常任同意）；
- 数据插件：manifest、注册表、人物/议会/场景包、锁文件；
- 代码插件：backend / tally policy / renderer 注册与注入；
- 旧版角色卡生成、相似度、扩展建议；
- CLI 端到端。

当前：**84 个测试通过**。

---

## 十三、设计取舍与限制

1. **人物卡不是立场表**：固定议题坐标容易把人物变成 caricature；新模型用世界观 + 决策启发式 + 来源正典。
2. **来源优先**：没有来源的判断标 `inferred`；直接引文必须有 `source_id`。
3. **时代视界**：历史人物面对现代议题只能类比推断，不能“开天眼”。
4. **研究是协作的**：Lead 发模板，子 agent 研究，Lead 校验并合并；不确定时问用户。
5. **程序与人物分离**：议长/书记/事实核查是程序角色，不是人物。
6. **元议程需要用户批准**：议会可以提案修改自身规则，但不能单方面生效。
7. **游戏/情景**：`world_state` 保留接口；情报不足时，议会可以提案要求 Lead 补充情报或定义接口。
8. **旧数据兼容**：v0.1 的 39 个原型和 `build` 命令保留，但新流程优先使用 `persona` + `session`。

---

## 十四、下一步（尚未实现）

1. **模式一收尾已基本完成**：fact_checker 支持主 Agent 传入的 `evidence` 证据包并引用 `E#`；完全自主的 web/read 调用仍不做，避免议会绕过主 Agent 的证据链。
2. **模式一盲评已做**：A/B 双顺序盲评 5/5 advisory 胜；但评审模型与生成模型同为 DeepSeek，同源偏好仍在。
3. **面板交互验证**：创建/刷新按钮已修正；用户已在 `ui_meta_demo` 走通“生成结构决议 → 批准”；修复后的 `minimal_meta_scripted_ui` 可用于验证 `fact_checker` 真实写入。
4. **模式二受限试点**：结构决议与面板已跑通；下一步接 WorldState / IssueQueue / Executive 执行回执。
5. **Persona 与 meeting 全绑定**：完整 15 席中的多数议员目前是通用角色。

当前已跑通：`runs/minimal_auto/meeting/minutes.md`（minimal）、`runs/executive_micro_relief_auto/meeting/minutes.md`（执行轨道单厅）、`runs/executive_micro_auto/meeting/minutes.md`（执行轨道死锁）、`runs/un_like_micro_auto/minutes.md`（executive → assembly）、`runs/un_like_constitutional_auto/minutes.md`（assembly → constitutional）、`runs/dsh_test/meeting/minutes.md`（DSH 工具调用）、`runs/un_like_full_scripted/minutes.md`（完整 15 席结构验证）、`runs/un_like_full_deepseek/minutes.md`（真实 15 席：执行委员会 0:15 全常任否决 → 大会 14:1 复审通过，等待用户）、`runs/minimal_meta_deepseek/meeting/minutes.md`（最小议会真实跑“优化议会结构”，3:0，等待用户）、`runs/advisory_eval/`（模式一 5 场景评估 + 盲评）、`runs/advisory_evidence_smoke/`（证据包实测）。
