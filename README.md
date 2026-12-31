# Council — 议会式多 Agent

> **先有承载思想的人物，再有议题和背景。**  
> 用辩论、修正、表决和用户批准，把多 Agent 的讨论变成可审计的决策结构。

## 简述

Council 是一个议会式多 Agent 插件：以长期人物内核和临时会议简报驱动提案、辩论、修正与表决；支持「参谋圆桌」为重要决策提供事实核查后的建议，也支持最小议会通过结构决议、经用户批准更新自身配置。已完成 DSH 工具/面板、模式一对照与盲评，以及模式二最小闭环；84 项测试通过。

---

## 当前状态

| 模块 | 状态 |
|---|---|
| 人物内核 / 会议简报 / 立场简报 | 已实现 |
| 模块化议会与会议引擎 | 已实现 |
| 插件系统与锁文件 | 已实现，8 个插件 |
| DSH Host 工具 + Web 面板 | 已实现，插件 0.5.0 |
| 模式一：参谋圆桌 | 已完成最小闭环、证据包与评估 |
| 模式二：议会优化自身结构 | 最小闭环已跑通：meta 会议 → 结构决议 → 用户批准 → 新配置 |
| 模式二：世界执行层（IssueQueue / WorldState / Executive 回执） | 未开始 |
| 测试 | 84 项通过 |

> 备份：`D:\项目\concil1`（模式一前）、`D:\项目\concil2`。  
> 旧版完整文档已保存在 [docs/README-legacy.md](docs/README-legacy.md)。

---

## 核心模型

```text
Persona Kernel（长期人物内核）
  身份、来源正典、世界观、决策启发式、修辞、张力与红线
          +
Session Brief（临时会议简报）
  议题、背景、议程类型、规则、世界状态、用户权力
          ↓
Runtime Prompt / Position Brief
          ↓
提案 → 辩论 → 修正 → 表决 → 用户裁决
```

人物卡不存固定议题立场，而是存“这个人会怎么想问题”。

---

## 两种使用模式

### 模式一：参谋圆桌

主 Agent 遇到重要或抽象决策时调用 `council_advise`：

```text
3 位参谋独立判断
  → 独立 fact_checker 核查关键 claim
  → 核查报告回灌参谋修正
  → 中立主席综合
  → recommendation / dissents / assumptions / unknowns / risks / evidence_gaps
```

- 主 Agent 可以先 `web_search`/`read`，把证据放进 `evidence`；
- fact_checker 引用 `E1/E2…`，每条核查返回 `evidence_ids`；
- 没有证据的 claim 标 `unknown/contested`，不编造来源；
- 一次约 8 次模型调用，适合高价值决策；
- 参谋只提供建议，不替代主 Agent/用户决定。

评估：

- 5 个场景对照：[docs/advisory-evaluation.md](docs/advisory-evaluation.md)
- 双顺序匿名盲评：[docs/advisory-blind-eval.md](docs/advisory-blind-eval.md)
- 结果：advisory 盲评 5/5 胜；但评审模型与生成模型同为 DeepSeek，存在同源偏好；
- **不能声称多 Agent 降低了幻觉率**；收益是显式暴露错误、假设、未知和证据缺口。

### 模式二：议会优化自身结构

最小议会（3 名投票议员 + 议长 + 书记）通过 meta 议程讨论自身结构：

```text
meta 会议完成且草案通过
  → 自动抽取 StructuralResolution
  → 白名单校验 + 生成 ParliamentDiff
  → 用户查看 changes/diff
  → 批准并应用 / 拒绝
  → 新议会配置 + provenance + 版本号
```

关键原则：

- 议会通过 ≠ 自动生效，必须用户批准；
- 不能关闭用户最终批准权；
- 不能通过结构变更放宽用户权力；
- 变更不执行任意代码；
- 保留旧配置，支持回滚；
- 自动抽取只提取最终草案明确要求的变更，不编造。

已实现：

- `StructuralResolution` / `StructuralChange`；
- `ResolutionExecutor`：校验、应用、diff、版本与 provenance；
- 自动抽取：`council/structural_extractor.py`；
- DSH 面板：meta 会议通过后“生成结构决议 → 查看 diff → 批准/拒绝”；
- Host API：`/council-api/structural/extract`、`/council-api/structural/apply`。

当前限制：

- 自动抽取主要覆盖 `chamber.roles` 与用户批准权；
- 席位、门槛、阶段、多厅等 target 执行器支持一部分，但面板流程未完整；
- 应用后需手动为新会议选择新配置；
- 世界状态/任务执行/结果回执尚未接入。

---

## 快速开始

环境：Python 3.12；依赖见 `requirements.txt`。

```powershell
$env:PYTHONIOENCODING='utf-8'
python -m unittest discover -s tests
python -m council plugin validate
python -m council plugin verify --lock council.lock.yaml
```

### 运行一次会议

```powershell
python -m council meeting auto `
  --scenario minimal_agent_demo `
  --out runs/minimal_auto `
  --backend scripted

# 真实 Agent
python -m council meeting auto `
  --scenario minimal_agent_demo `
  --out runs/minimal_deepseek `
  --backend deepseek
```

通过 bridge / 面板创建 run：

```powershell
python -m council.bridge create --scenario minimal_agent_demo --out runs/demo --backend scripted
python -m council.bridge start --run runs/demo
python -m council.bridge status --run runs/demo
python -m council.bridge minutes --run runs/demo
python -m council.bridge decide --run runs/demo --decision approve --reason "同意"
```

### 模式一：参谋圆桌

DSH 中直接调用 `council_advise`；已有证据时传入 `evidence`：

```json
{
  "question": "是否应批准将明年市场预算增加 20%？",
  "context": "现有数据不足，只有一份行业报告和公司内部记录。",
  "options": ["批准增加 20%", "维持预算", "先做 6 周试点"],
  "evidence": [
    {
      "title": "行业报告摘要",
      "url": "https://example.test/report",
      "snippet": "行业增速 15%，但样本仅覆盖 20 家头部企业。"
    }
  ]
}
```

CLI：

```powershell
python -m council.bridge advise --request-file requests/my_advice.json
```

### 模式二：最小结构优化

DSH 面板流程：

1. 创建 `minimal_meta_demo` 会议并启动；
2. 会议到 `awaiting_user` 后由用户批准；
3. 在会议详情点“生成结构决议”；
4. 查看 changes / diff，点“批准并应用”或“拒绝”。

注意：`ui_meta_demo` 使用 scripted 后端时，通用修正案可能覆盖事实核查员条款；演示请使用修正后的 `minimal_meta_demo` 或真实 DeepSeek 元议程。

CLI：

```powershell
python -m council.bridge structural-extract --run runs/<runId>
python -m council.bridge structural-apply --run runs/<runId> --user-approved
```

---

## DSH 插件

包：[packages/council-dsh/](packages/council-dsh/)（0.5.0）。

Host 工具：

```text
council_advise             参谋圆桌（支持 evidence）
council_meeting_create     创建 run
council_meeting_start      后台启动 run
council_meeting_status     查询阶段/票数/草案
council_meeting_minutes    读取纪要
council_meeting_list       列出 runs
council_meeting_decide     用户裁决（Agent 不能自行批准）
```

面板：

- 侧栏 `sidebar.panellist` 的 `Council`；
- 中央 `main` 的 `council` 面板；
- 创建/启动/删除、阶段/票数/草案/时间线；
- MeetingBrief 议题输入；
- 结构决议的生成、diff 查看与批准/拒绝。

HTTP：

```text
GET  /council-api/list
GET  /council-api/status?runId=...
GET  /council-api/inspect?runId=...
GET  /council-api/minutes?runId=...
POST /council-api/create
POST /council-api/start
POST /council-api/decide               (需要 x-council-user-action: 1)
POST /council-api/structural/extract
POST /council-api/structural/apply     (需要 x-council-user-action: 1)
DELETE /council-api/delete
```

---

## 目录结构

```text
council/                 Python 核心：人物、会议、议会、插件、模式一/二
packages/council-dsh/    DSH Host + Client 插件
configs/                 人物请求、会议简报、议会请求、结构决议样例
parliaments/             议会配置与版本
personas/                人物内核
runs/                    会议/评估产物
tests/                    unittest 测试
scripts/                  评估与辅助脚本
docs/                    设计文档
```

---

## 测试与验证

```text
python -m unittest discover -s tests    → 84 tests OK
python -m council plugin verify         → 8 个插件，校验通过
```

已知限制：

- 模式一 fact_checker 依赖主 Agent 提供证据包，不自主联网；
- 盲评是同一模型盲源评审，不是独立模型/人类评审；
- 完整 15 席中的多数议员仍是通用角色；
- 模式二结构决议仅覆盖最小范围，世界执行层尚未开始。

---

## 下一步

1. 模式二：接入 `WorldState` / `IssueQueue` / `Executive`，形成“决议 → 执行 → 回执 → 复审”闭环；
2. 模式二：完善结构变更的面板审阅与编辑（席位、门槛、阶段、多厅）；
3. 模式一：独立模型/人类盲评，提高证据核查覆盖；
4. 人物与会议全绑定：完整 15 席注入人物内核与 Position Brief；
5. 将结构决议自动关联到下一场会议。

---

## 文档

- [模式一评估](docs/advisory-evaluation.md)
- [模式一盲评](docs/advisory-blind-eval.md)
- [模式二最小元议程方案与验证](docs/mode2-minimal-meta-plan.md)
- [插件化计划](docs/pluginization-plan.md)
- [旧版 README](docs/README-legacy.md)
