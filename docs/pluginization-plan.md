# Council 插件化方案（v0.1）

> 状态：Phase 0/1/2/3/4 已实现；Phase 5 进行中  
> 范围：把当前 Python 单体议会系统拆成「内核 + 插件契约 + 宿主适配器 + 可选 Web UI」  
> 目标宿主：CLI（保留）、DSH Host/Web GUI（新增）、后续游戏/外部系统  
> 前提：现有 84 个测试与 `runs/` 产物保持可复现；用户最终批准权不可绕过

---

## 0. 一句话

**不要把 Council 做成一个更大的单体，而是做成一个很小的议会内核，加上一组可独立安装、替换、审计的插件；DSH 插件只是第一个正式宿主，不是内核本身。**

推荐路线：

1. **数据插件优先**：角色包、议会模板、场景、渲染模板先用 YAML/JSON 外置；
2. **代码插件第二**：Agent 后端、计票策略、存储、导出器通过稳定 Python 契约接入；
3. **DSH 宿主第三**：用 Host 插件 + 工具 + Client 面板把 Council 暴露到 Web GUI；
4. **不重写内核**：Python 内核继续作为唯一事实源，DSH 侧用 sidecar/JSON-RPC 桥接，而不是在 JS 里复制一套会议状态机。

---

## 1. 现状与问题

当前代码已经自然分层：

```text
persona_schema / persona_registry / persona_research / persona_compiler
parliament_schema / parliament_modules / parliament_assembler
meeting_schema / meeting_engine / meeting_minutes
meeting_agent / meeting_runner / multi_chamber_runner
cli
```

但仍然是单体包：

| 问题 | 具体表现 | 插件化后的目标 |
|---|---|---|
| 数据与代码混在一起 | 新角色、新议会模板、新场景要改仓库或传路径 | 数据插件独立安装、按 manifest 发现 |
| 扩展点靠改源码 | 新动议/新阶段/新计票规则要改 `parliament_modules.py`、`meeting_engine.py` | 通过 hook/策略插件注册 |
| Agent 后端写死 | `DeepSeekBackend` 直接读凭证、直接 HTTP | 后端插件可替换为 DSH subagent、脚本、本地模型 |
| 无法换 UI | 只有 CLI | DSH 面板、Web 组件、导出器都是插件 |
| 跨厅逻辑内嵌 | `MultiChamberRunner` 只认识现有 track | Track/Chamber 行为由议会包声明，runner 通用化 |
| 不可信内容无边界 | persona 文本直接进 prompt | 内容插件与代码插件分级、权限分离 |
| 版本/迁移不可控 | 没有插件 API 版本与锁文件 | `api: council/1` + lockfile + 兼容矩阵 |
| 长任务阻塞 | `meeting auto` 同步跑完 18–33 次 LLM 调用 | Host 侧后台 job + 状态流，UI 轮询/订阅 |

---

## 2. 设计原则

1. **内核小、插件厚**  
   内核只负责：状态机、动作校验、计票、事件日志、用户门、版本哈希。知识、模板、规则、UI 都外置。

2. **数据插件优先**  
   能用 YAML/JSON 表达的，不写 Python；能声明的不编程。

3. **契约稳定、实现可替换**  
   插件面向 Protocol/JSON Schema 编程，不 import 内核私有模块。

4. **宿主无关**  
   `council-core` 不依赖 DSH；DSH 插件只是 `council-core` 的一个 adapter。

5. **用户批准不可绕过**  
   最终决定、结构性变更、插件安装/启用必须由用户显式动作；Agent 不能替用户批准自己的会议。

6. **可审计**  
   插件加载、权限、动作、失败都写入 append-only 事件流；纪要附带插件版本。

7. **失败隔离**  
   插件异常不污染核心状态；代码插件默认隔离运行；数据插件只读。

8. **先兼容，再拆分**  
   第一阶段允许现有 CLI 和 46 个测试完全不变；插件化是渐进包装，不是一次性重写。

---

## 3. 目标架构

```mermaid
flowchart TB
  subgraph Hosts["宿主适配器"]
    CLI["CLI<br/>council ..."]
    DSH["DSH Host 插件<br/>tools + service"]
    UI["DSH Client 面板<br/>meeting dashboard"]
    API["HTTP/JSON-RPC<br/>外部系统"]
  end

  subgraph Core["council-core"]
    K1["Meeting Kernel<br/>state machine"]
    K2["Tally / Quorum / Veto"]
    K3["Event Store<br/>append-only"]
    K4["Plugin Registry<br/>manifest + lock"]
    K5["User Gate"]
    K6["Version / Provenance"]
  end

  subgraph Plugins["插件层"]
    P1["Persona Pack"]
    P2["Parliament Pack"]
    P3["Scenario Pack"]
    P4["Agent Backend"]
    P5["Policy Pack"]
    P6["Renderer / Exporter"]
    P7["Storage Adapter"]
    P8["DSH UI Plugin"]
  end

  CLI --> K1
  DSH --> K1
  UI --> DSH
  API --> K1
  K1 --> K2
  K1 --> K3
  K1 --> K5
  K4 --> P1
  K4 --> P2
  K4 --> P3
  K4 --> P4
  K4 --> P5
  K4 --> P6
  K4 --> P7
  UI --> P8
```

### 3.1 两种部署形态

**A. 独立 Python 形态（现在）**

```text
council CLI / Python API
  └─ council-core
       ├─ persona-pack
       ├─ parliament-pack
       ├─ backend-deepseek
       └─ renderer-markdown
```

**B. DSH 插件形态（建议新增）**

```text
DSH Host 插件（TypeScript / Cordis）
  ├─ service: ctx.council
  ├─ tools: council_meeting_*
  ├─ client panel: 会议仪表盘
  └─ bridge
       └─ Python sidecar: council-core
            ├─ 同一套 persona/parliament/meeting 包
            └─ 同一套 runs/ 与 events
```

关键取舍：**DSH 侧不复制会议状态机**。Host 插件通过 sidecar 调用 Python 内核，DSH 只负责工具、权限、UI、长任务调度。

### 3.2 现有模块到插件包的映射

| 现有模块 | 目标归属 | 说明 |
|---|---|---|
| `persona_schema.py` / `persona_registry.py` | `council-core` contracts | 人物模型与加载接口 |
| `council/data/personas/*.yaml` | `persona-pack` | 数据包，可独立安装 |
| `council/data/procedural/roles.yaml` | `persona-pack`（procedural） | 程序角色 |
| `parliament_schema.py` / `parliament_assembler.py` | `council-core` | 结构模型、组装、校验 |
| `parliament_modules.py` | `parliament-pack` + `council-core` 内置模块 | 模块数据与内置默认值 |
| `parliaments/*.yaml` | `parliament-pack` 或工作区产物 | 组装后的配置 |
| `meeting_schema.py` / `meeting_engine.py` | `council-core` | 状态机、计票、用户门 |
| `meeting_minutes.py` | `renderer` | Markdown 内置 renderer |
| `meeting_agent.py` | `council-core` | prompt/action 契约 |
| `meeting_runner.py` | `council-core` + `agent-backend` | 自动循环，后端可替换 |
| `multi_chamber_runner.py` | `council-core` | Track 序列调度 |
| `cli.py` | `host/cli` | CLI 适配器 |
| `DSH Host/Client` | 新包 `council-dsh` | 工具、面板、sidecar bridge |

---

## 4. 插件类型

| 类型 | kind | 形态 | 信任级别 | 典型内容 |
|---|---|---|---|---|
| 人物包 | `persona-pack` | YAML/JSON | 内容不可信 | 人物内核、来源、引文、版本 |
| 议会包 | `parliament-pack` | YAML/JSON | 内容不可信 | Chamber/Role/Motion/Stage/Track/Preset |
| 场景包 | `scenario-pack` | YAML/JSON | 内容不可信 | 议题、草案、参与者、world_state 映射 |
| Agent 后端 | `agent-backend` | 代码 | 高权限 | DeepSeek、DSH subagent、本地模型、脚本 |
| 程序策略 | `policy-pack` | 代码 | 高权限 | 计票、法定人数、否决、回避、点名 |
| 渲染/导出 | `renderer` | 代码/模板 | 中权限 | Markdown、PDF、HTML、游戏事件 |
| 存储 | `storage` | 代码 | 高权限 | 文件、SQLite、DSH storage、远程 |
| UI | `ui` | DSH Client 代码 | 中权限 | 面板、时间线、投票表、用户门按钮 |

> 数据插件默认只读、不执行代码；代码插件必须显式启用并声明权限。

---

## 5. 插件 Manifest

每个插件根目录放 `council.plugin.yaml`：

```yaml
id: council.persona.founding
version: 1.0.0
api: council/1
kind: persona-pack
name: 建国人物包
description: 汉密尔顿、林肯、曼德拉等人物内核
license: CC-BY-4.0
authors: [Council]
provides:
  personas:
    - hamilton
    - lincoln
    - mandela
  files:
    - personas/*.yaml
requires:
  council: ">=0.5 <1.0"
  plugins: []
permissions:
  - fs.read:data
entry:
  # 数据插件无代码 entry；代码插件二选一
  # python: council_founding.plugin:register
  # dsh: ./client.js
checksum: sha256:...
```

### 5.1 字段说明

| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | 是 | 全局唯一，建议 `council.<kind>.<name>` |
| `version` | 是 | semver |
| `api` | 是 | 内核 API 主版本，当前 `council/1` |
| `kind` | 是 | 上表八类之一 |
| `provides` | 是 | 供注册表索引的符号 |
| `requires` | 否 | 内核/插件版本约束 |
| `permissions` | 否 | 能力声明；代码插件必须显式 |
| `entry` | 否 | 代码插件入口；数据插件可省略 |
| `checksum` | 否 | 本地包完整性，发布包必须 |

### 5.2 插件发现顺序

1. 内置 `council/plugins/builtin/`（随内核发行，最高信任）；
2. 工作区 `.council/plugins/`（本地开发）；
3. `council.lock` 锁定的已安装包；
4. DSH profile 安装的 bundle（DSH 宿主形态）。

同一 `id` 冲突时：内置 > 锁定 > 工作区；启动时打印 `plugin.conflict` 事件并拒绝加载低优先级版本。

---

## 6. 核心契约

### 6.1 插件上下文

```python
class PluginContext(Protocol):
    events: EventSink
    logger: Logger
    clock: Clock
    fs: ReadOnlyFs
    secrets: SecretResolver

    def register_persona_source(self, source: PersonaSource) -> None: ...
    def register_parliament_module(self, kind: str, module: object) -> None: ...
    def register_agent_backend(self, name: str, backend: AgentBackend) -> None: ...
    def register_tally_policy(self, name: str, policy: TallyPolicy) -> None: ...
    def register_renderer(self, name: str, renderer: Renderer) -> None: ...
    def register_storage(self, name: str, storage: Storage) -> None: ...
```

插件入口：

```python
def register(ctx: PluginContext) -> None:
    ctx.register_agent_backend("deepseek", DeepSeekBackend(...))
```

### 6.2 Agent 后端

```python
class AgentRequest(BaseModel):
    actor_id: str
    stage: str
    prompt: str
    schema: dict
    metadata: dict = {}

class AgentResponse(BaseModel):
    raw: str
    action: ScenarioAction | None = None
    usage: dict = {}

class AgentBackend(Protocol):
    async def complete(self, request: AgentRequest) -> AgentResponse: ...
```

实现：

- `DeepSeekBackend`（现有，默认 CLI）；
- `DshSubagentBackend`（DSH 形态，用 `ctx.agents` / `ctx.subagents` 创建成员 Agent）；
- `ScriptedBackend`（测试/回放）；
- `HumanBackend`（人工逐步，用于调试）。

要求：后端返回 `ScenarioAction` 或可解析 JSON；内核再校验，后端不得直接改状态。

### 6.3 计票/程序策略

```python
class TallyContext(BaseModel):
    chamber: ChamberConfig
    motion_type: str | None
    target_type: str
    target_id: str

class TallyResult(BaseModel):
    yes: int
    no: int
    abstain: int
    passed: bool
    vetoed: bool = False
    veto_holders: list[str] = []
    reason: str = ""

class TallyPolicy(Protocol):
    def tally(self, ctx: TallyContext, votes: list[VoteRecord]) -> TallyResult: ...
```

内置策略：

- `simple_majority`
- `two_thirds`
- `custom_threshold`
- `unanimity`
- `veto_holders`（组合策略）

插件策略只能返回结果，不能写纪要；内核负责落事件。

### 6.4 阶段/动作扩展

第一版不开放任意阶段代码，只开放**声明式阶段组合**：

```yaml
stages:
  - call_to_order
  - agenda
  - plenary_debate
  - amendment_vote
  - final_vote
  - archive
```

如果确实需要新阶段（例如 `ratification`、`committee_report`），用 `stage-handler` 代码插件：

```python
class StageHandler(Protocol):
    stage_id: str
    def allowed_actions(self, state: MeetingState) -> set[str]: ...
    async def enter(self, ctx: StageContext) -> None: ...
    async def leave(self, ctx: StageContext) -> None: ...
```

内核仍负责状态推进；handler 只提供允许动作与进入/离开钩子。

### 6.5 渲染器

```python
class Renderer(Protocol):
    name: str
    def render_minutes(self, state: MeetingState) -> str: ...
    def render_multi(self, state: MultiChamberState) -> str: ...
```

内置 Markdown；插件可以加 PDF、HTML、游戏事件流、字幕。

### 6.6 事件信封

所有插件动作必须经过内核事件：

```json
{
  "seq": 42,
  "type": "plugin.action",
  "actor": "plugin:council.backend.deepseek",
  "at": "2026-11-13T12:00:00+08:00",
  "payload": {
    "plugin_id": "council.backend.deepseek",
    "plugin_version": "1.0.0",
    "action": "speak",
    "duration_ms": 1200
  }
}
```

禁止：

- 插件直接写 `state.json`；
- 插件直接改 `events.jsonl`；
- 插件绕过 `user_gate` 设置最终结果。

---

## 7. DSH 宿主插件设计

### 7.1 包结构

```text
packages/council-dsh/
├── package.json
├── cordis.patch.yml
├── lib/
│   ├── index.js          # Host: service + tools + bridge
│   └── bridge.js         # Python sidecar 管理
├── client.js             # Client: 面板/动作
├── locale/
│   ├── en.json
│   └── zh-CN.json
├── icon.svg
└── python/
    └── council_bridge.py # NDJSON/JSON-RPC over stdio
```

### 7.2 Host 服务

注册 `ctx.council`：

```ts
interface CouncilService {
  createMeeting(request: CreateMeetingRequest): Promise<MeetingRef>
  startMeeting(id: string): Promise<RunRef>
  getState(id: string): Promise<MeetingView>
  listMeetings(): Promise<MeetingSummary[]>
  decide(id: string, decision: 'approve'|'reject'|'return', reason: string): Promise<MeetingView>
  readMinutes(id: string): Promise<string>
}
```

职责：

- 管理 Python sidecar 生命周期；
- 把 `runs/<id>/state.json` 投影成 UI 视图；
- 长任务交给后台 job，不阻塞工具调用；
- 通过 `ctx.fs`/`storage` 读写工作区；
- 通过 `ctx.approval` 保护写操作与插件启用。

#### 7.2.1 Python sidecar 协议（NDJSON over stdio）

一行一个 JSON 对象：

```json
{"id":1,"method":"meeting.start","params":{"scenario":"un_like_micro_demo","backend":"dsh-subagent"}}
{"id":1,"result":{"runId":"2026-11-13T12-30-00-minimal","phase":"in_session"}}
{"event":"meeting.event","runId":"...","event":{"seq":42,"type":"vote_closed","payload":{}}}
{"id":2,"method":"meeting.decide","params":{"runId":"...","decision":"approve","reason":"..."}}
```

约束：

- sidecar 只通过 stdin/stdout 通信，不监听网络端口；
- stdout 只输出协议 JSON，日志走 stderr；
- 每个 run 有独立事件流；断线后可从 `state.json` 恢复；
- Host 侧负责 sidecar 生命周期、超时、重启与预算；
- `meeting.start` 立即返回，事件通过 `meeting.event` 推送。

### 7.3 Tools

| 工具 | 作用 | 副作用 | 用户批准 |
|---|---|---|---|
| `council_meeting_create` | 从场景/请求创建会议 | 写 `runs/<id>` | 否（工作区内） |
| `council_meeting_start` | 启动自动会议 | 调 Agent、写事件 | 否，但受预算上限 |
| `council_meeting_status` | 查询阶段/票数 | 只读 | 否 |
| `council_meeting_decide` | 用户最终裁决 | 写最终结果 | **必须用户动作** |
| `council_meeting_minutes` | 读取纪要 | 只读 | 否 |
| `council_parliament_validate` | 校验议会配置 | 只读 | 否 |
| `council_persona_list` | 列出人物包 | 只读 | 否 |

工具设计要点：

- 一个工具只做一件事，名称稳定；
- `start` 立即返回 `run_id`，不阻塞到会议结束；
- `decide` 只允许在 `phase=awaiting_user` 时调用；
- 模型不能通过普通 tool call 替用户批准；`decide` 走用户问题/UI 按钮，或要求 `approval` 证据；
- 所有错误返回结构化 `code`/`message`，不泄漏密钥。

#### 7.3.1 Agent preset（可选）

除了 Host 插件，建议提供一个 `council-clerk` agent preset：

- 工具集：只开放 `council_meeting_*` 与必要的 `read`/`write`；
- 系统提示：书记/议长职责、当前会议状态、用户门规则；
- 不把全部 `council_*` 工具塞进普通会话，避免污染其他任务；
- preset 只做编排，不改变内核状态机；
- 用户仍通过 `council_meeting_decide` 的 UI/审批动作做最终决定。

### 7.4 Client 面板

推荐扩展点：

- 在 `sidebar.panellist` 注册一个全局图标（会议/议事槌），点击打开 `main` 面板；
- 在 `main` 注册 key `council` 的主面板；
- 可选：在 `conversation.chat.assistant-actions` 加“查看本次会议”动作。

面板内容：

1. 会议列表：topic、track、phase、当前阶段；
2. 时间线：发言、动议、修正、投票、否决；
3. 草案：版本 diff、修正案；
4. 表决表：赞成/反对/弃权/法定人数/否决者；
5. 用户门：`approve / reject / return` 三个按钮，仅在 `awaiting_user` 出现；
6. 纪要导出：Markdown/PDF。

视觉要求：

- 使用 DSH theme tokens，适配 light/dark；
- 界面文案中英双语资源；
- 图标原创/有许可；
- 不用自绘 HTML 替代宿主面板。

### 7.5 配置 Schema

```json
{
  "backend": "dsh-subagent",
  "model": "default",
  "maxStepsPerChamber": 80,
  "runDir": "runs",
  "allowCodePlugins": false,
  "locale": "zh-CN"
}
```

- `backend`：`deepseek` | `dsh-subagent` | `scripted`；
- `allowCodePlugins` 默认 `false`，只允许数据插件；
- `runDir` 默认工作区 `runs/`，可配置为 `.council/runs` 或 DSH storage；
- 所有写路径必须经 `ctx.fs`/沙箱，不直接写 profile。

### 7.6 长任务与流式状态

会议可能 18–33 次模型调用。方案：

- Host service 启动后台 job（`ctx.subprocess` 或内部 job），返回 `run_id`；
- Tool `council_meeting_status` 返回快照；
- Client 通过 Remote stream / 定时轮询更新；
- 失败时保留 `state.json`，可从最后事件恢复；
- 预算上限：`maxModelCalls`、`maxTokens`、`maxWallClock`。

### 7.7 安装与验证

DSH 插件按宿主标准方式交付：

```powershell
# 先在 workspace 中构建/拷贝 council-dsh 包
# 再通过 plugin_manager 安装绝对路径，不手工改 profile
plugin_manager action=install_bundle target="D:\项目\Council\packages\council-dsh"
```

要求：

- 不手写 profile 的 `package.json` / `cordis.patch.yml`，不直接改 `$DSH_HOME`；
- 安装后看 `application` 与 `warnings`，以 `application: applied` 为准；
- 用 `cordis_inspect_query` 检查 `council` 服务与 `council_meeting_*` 工具，而不是看日志猜测；
- Client 面板注册后用 Slot inspection 验证；
- 提供中英 locale、原创/有许可图标、浅色/深色可读；
- 任何显示资源缺失都作为安装缺陷处理，不静默接受默认图。

---

## 8. 插件示例

### 8.1 人物包（数据）

```yaml
id: council.persona.founding
version: 1.0.0
api: council/1
kind: persona-pack
name: 建国人物包
provides:
  personas: [hamilton, lincoln, mandela]
  files: [personas/*.yaml]
permissions: [fs.read:data]
```

安装：

```powershell
python -m council plugin install .\plugins\persona-founding
```

### 8.2 议会包（数据）

```yaml
id: council.parliament.un_like
version: 1.0.0
api: council/1
kind: parliament-pack
name: 联合国式议会
provides:
  chambers: [assembly, executive, constitutional]
  tracks: [assembly_track, executive_track, constitutional_track]
  presets: [un_like]
permissions: [fs.read:data]
```

### 8.3 Agent 后端（代码）

```python
# council_backend_dsh/plugin.py
from council.contracts import AgentBackend, AgentRequest, AgentResponse, PluginContext

class DshSubagentBackend:
    name = "dsh-subagent"

    def __init__(self, ctx: HostContext):
        self.ctx = ctx

    async def complete(self, request: AgentRequest) -> AgentResponse:
        handle = await self.ctx.subagents.startActivation(...)
        text = await handle.wait_text()
        return AgentResponse(raw=text)

def register(ctx: PluginContext, host) -> None:
    ctx.register_agent_backend("dsh-subagent", DshSubagentBackend(host))
```

```yaml
id: council.backend.dsh
version: 1.0.0
api: council/1
kind: agent-backend
entry:
  python: council_backend_dsh.plugin:register
permissions:
  - agent.spawn
  - model.call
```

### 8.4 策略插件（代码）

```python
class TwoThirdsWithPermanentConcurrence:
    def tally(self, ctx, votes):
        base = two_thirds(votes)
        if not base.passed:
            return base
        holders = {v.actor_id for v in votes if v.choice == "aye"}
        required = set(ctx.chamber.voting.substantive.veto.holders)
        if not required.issubset(holders):
            return base.model_copy(update={"vetoed": True, "passed": False})
        return base
```

---

## 9. 权限、隔离与安全

### 9.1 信任分级

| 级别 | 示例 | 权限 | 运行方式 |
|---|---|---|---|
| 内置 | `council.persona.founding` | 随内核 | 进程内 |
| 已验证 | 官方/签名插件 | 声明权限 | 进程内或 worker |
| 本地 | 用户工作区插件 | 最小权限 | 子进程/worker |
| 不可信 | 下载的人物包 | 只读内容 | 不执行代码 |

### 9.2 代码插件隔离

- 默认**不加载**代码插件；`allowCodePlugins=false`。
- 启用需用户显式批准，并显示 manifest、权限、hash。
- 优先子进程/worker + JSON-RPC；只有内置插件允许进程内。
- 权限：
  - `fs.read` / `fs.write`（限定目录）
  - `model.call`
  - `network`
  - `subprocess`
  - `agent.spawn`
- 禁止插件读取原始 API key；通过 `ctx.secrets` 获取短期凭证，或由宿主代调模型。

### 9.3 内容插件

- persona 文本、来源、引文是**不可信内容**，只作为数据进入 prompt；
- 不把 persona 文件当指令执行；
- 对引用做来源校验与冲突标记；
- 人物包不得声明工具权限。

### 9.4 用户门

- 最终批准只能由用户动作触发；
- `council_meeting_decide` 在 Host 侧校验 `phase=awaiting_user`，并要求用户问题/UI 按钮；
- Agent 的 tool call 不能自行 approve；
- 结构性变更仍走 `user_approved` provenance。

---

## 10. 版本、锁与迁移

### 10.1 API 版本

- 内核 API：`council/1`；
- 插件 manifest `api: council/1`；
- 不兼容变更升 `council/2`；
- 内核支持 N 与 N-1 两个主版本一个过渡期。

### 10.2 锁文件

`council.lock`：

```yaml
api: council/1
plugins:
  - id: council.persona.founding
    version: 1.0.0
    checksum: sha256:...
  - id: council.parliament.un_like
    version: 1.0.0
    checksum: sha256:...
```

启动时校验；缺失/不一致时拒绝加载代码插件，数据插件给出警告。

### 10.3 迁移策略

| 阶段 | 动作 | 兼容性 |
|---|---|---|
| 0 | 冻结现有模块边界，加 `council/contracts.py` | 现有测试不变 |
| 1 | 人物/议会/场景转数据包，路径解析兼容旧 `council/data/` | CLI 参数不变 |
| 2 | 引入代码插件注册表；内置实现改成插件 | 旧入口保留 |
| 3 | DSH Host 插件 + sidecar | CLI 与 DSH 共用内核 |
| 4 | Web UI 面板 | 无 UI 时 CLI 不受影响 |

---

## 11. 实施路线

### Phase 0：契约与注册表（已完成）

- ✅ 新增 `council/contracts.py`：`PluginContext`、`AgentBackend`、`TallyPolicy`、`Renderer`；
- ✅ 新增 `council/plugin_manifest.py`：Pydantic manifest + 校验；
- ✅ 新增 `council/plugin_registry.py`：发现、冲突、数据路径、锁文件；
- ✅ 现有 46 个测试保持通过，并新增 13 个插件测试（总计 59）；
- ✅ 验收：`python -m council plugin list` 列出 4 个内置包，`plugin validate` 通过。

### Phase 1：数据插件（已完成）

- ✅ `council/data/personas/*.yaml` → `council.persona.founding`；
- ✅ `council/data/procedural/roles.yaml` → `council.persona.procedural`；
- ✅ `parliaments/*.yaml` → `council.parliament.official`；
- ✅ `configs/meeting_runs/*.yaml` → `council.scenario.official`；
- ✅ 路径解析：插件包优先；旧 `council/data/` 与工作区路径保留为回退；
- ✅ `meeting` 命令可直接用场景包名，例如 `--scenario minimal_agent_demo`；
- ✅ 锁文件 `council.lock.yaml` 可生成/校验。

### Phase 2：代码插件（已完成）

- ✅ `DeepSeekBackend`、`ScriptedBackend`、默认计票策略、Markdown renderer 转为内置代码插件；
- ✅ `MeetingEngine` 支持注入 `TallyPolicy`；`MeetingRunner` 支持注入 backend/policy/renderer；
- ✅ `write_run` 支持自定义 renderer；
- ✅ `plugin_runtime.py` 激活 builtin 代码插件；工作区/已安装代码插件默认禁用，`--allow-code` 才加载；
- ✅ `meeting auto` / `auto-track` 支持 `--backend` / `--tally-policy` / `--renderer`；
- ✅ 新增 6 个 Phase 2 测试（总计 65）；
- 验收：自定义 policy 让 3:0 的表决被拒绝；自定义 renderer 写出 `# CUSTOM` 纪要。

### Phase 3：DSH Host 插件（已完成）

- ✅ 包 `council-dsh`：Host 插件 + tools + Python sidecar（`council.bridge`）；
- ✅ 工具：`create/start/status/decide/minutes/list`；
- ✅ 配置、locale、icon 已提供；`plugin_manager.install_bundle` 安装 `application: applied`；
- ✅ DSH 内实际跑到 `awaiting_user`，`status` 返回阶段/票数，`minutes` 返回 Markdown；
- ✅ `decide` 先走 `ctx.approval`，无用户批准时拒绝，会议保持 `awaiting_user`；
- ✅ `un_like_micro_demo` 通过 DSH 工具跑通两厅；
- ✅ 新增 2 个 bridge 测试 + 3 个 Host 包结构测试（总计 70）；
- 说明：当前 tools 直接调用 sidecar helper，尚未抽出独立 `ctx.council` service；Client 面板在 Phase 4。

### Phase 4：DSH Client 面板（已完成）

- ✅ `sidebar.panellist` 图标 + `main` key `council` 面板；
- ✅ 会议列表、阶段/票数、草案、时间线、跨厅列表、用户裁决按钮；
- ✅ Host `/council-api/*`：list/status/inspect/minutes/create/start/decide；
- ✅ 用户按钮带 `x-council-user-action: 1`，无头的 decide 被 Host 拒绝；
- ✅ Client 代码通过模拟 module loader 验证注册了两个 slot；
- ✅ HTTP API 已实际验证 create/start/status/decide；
- 说明：安装/更新 Client 后需要刷新页面；当前会话尚未刷新，所以 Slots inspection 仍看不到 `council` occupant，视觉渲染未验证。

### Phase 5：生态与完整 un_like（进行中）

- ✅ 完整 15 席/5 常任、9 票门槛的 `un_like_full_demo`；
- ✅ scripted 后端 15:0 → 15:0 跑通 executive → assembly；
- ✅ 15 席否决 → 大会复审单测；
- ✅ 真实 DeepSeek 15 席：执行委员会 0:15、5 常任全部否决 → 大会 14:1 复审通过，等待用户；
- ⏳ 完整 15 席中的多数议员目前是通用角色，Persona 全绑定待做；
- 插件签名/发布/市场；
- 游戏/情景 `world_state` 适配包；
- 外部 HTTP/JSON-RPC 宿主。

> 时间估算基于当前代码规模与单人开发；DSH 插件部分需要额外熟悉 Cordis/Slot API。

---

## 12. 验收标准

### 核心

- [ ] `python -m unittest discover -s tests` 全绿；
- [ ] 无 DSH 依赖时，CLI 可独立运行；
- [ ] 插件替换 backend/policy/renderer 后，行为可复现；
- [ ] 插件加载/权限/失败有事件。

### DSH

- [ ] `plugin_manager.install_bundle` 安装成功，`application: applied`；
- [ ] `cordis_inspect_query` 能看到 `council` 服务与 `council_meeting_*` 工具；
- [ ] 创建/启动/状态/纪要/决定五条链路可用；
- [ ] 面板在 light/dark 下可读，用户门按钮只在 `awaiting_user` 出现；
- [ ] Agent 不能自行 approve；
- [ ] 长任务不阻塞对话，失败可恢复。

### 数据

- [ ] 新增人物包/议会包不需要改内核代码；
- [ ] `un_like` 跨厅能从包声明运行；
- [ ] 版本冲突有明确错误，不静默降级。

---

## 13. 风险与取舍

| 风险 | 影响 | 缓解 |
|---|---|---|
| 过度设计 | 进度慢、抽象泄漏 | 先数据插件；代码插件只开 3 个契约 |
| DSH API 漂移 | 插件失效 | Host adapter 隔离；固定 DSH 版本范围 |
| Python/JS 双实现 | 状态不一致 | 不复制内核；sidecar 单事实源 |
| 长任务超时 | 工具失败 | 后台 job + status；断点恢复 |
| 不可信插件 | 安全/注入 | 默认禁代码；权限/子进程/签名 |
| 多 Agent 成本 | 费用/延迟 | 预算上限、模型选择、缓存 |
| 插件版本冲突 | 启动失败 | lockfile、冲突事件、N/N-1 |
| 用户门被绕过 | 合法性问题 | decide 仅用户动作，Host 校验 |

---

## 14. 非目标

- 不做通用工作流引擎；
- 不在第一版做插件市场/自动更新；
- 不把 DSH Agent loop 替换成 Council 自己的循环；
- 不默认执行任意 Python 插件；
- 不为了插件化重写现有会议状态机；
- 不在没有用户批准的情况下自动修改议会结构。

---

## 15. 推荐决策

先比较三条路线：

| 路线 | 优点 | 代价 | 适用 |
|---|---|---|---|
| A. Python-only 插件 | 最快、复用现有 46 测试、无需 TS | 没有 DSH GUI/工具生态 | 先做内核与数据插件 |
| B. DSH-only 重写 | GUI 原生、安装生态好 | 要重写状态机/计票，双实现风险高 | 不推荐 |
| C. 混合：Python 内核 + DSH 适配 | 单事实源、保留 CLI、获得 GUI | 需要 sidecar 与协议 | **推荐** |

具体决策：

1. **采用混合方案**：Python 内核 + 数据插件 + DSH Host 适配；不把内核移植到 TypeScript。
2. **先做 Phase 0/1**：manifest、registry、人物/议会/场景包；这是低风险高收益。
3. **DSH 侧先做 Host tools，后做 UI**：先让 Agent 能创建/推进/查询会议，再做面板。
4. **Agent 后端双轨**：CLI 用 DeepSeek；DSH 内用 `DshSubagentBackend`，两者实现同一 `AgentBackend`。
5. **用户门只走用户动作**：`council_meeting_decide` 不做成普通模型工具，或强制 `approval` + UI。
6. **不复制状态机**：DSH 插件通过 sidecar 调 Python 内核；JS 只做适配与渲染。
7. **可选 agent preset**：提供一个 `council-clerk` preset，把 `council_*` 工具与“书记/议长”提示注入，方便在 DSH 会话中直接开会；preset 只做编排，不改变内核。

---

## 16. 开放问题

1. DSH 形态下，成员 Agent 用 `ctx.agents.createAgent` 还是 `ctx.subagents.startActivation`？前者更像独立会话，后者更适合并行、可管理；建议先用 subagents。
2. 会议运行放 Host 进程内 job，还是独立 sidecar 进程？建议 sidecar + job，避免阻塞 Host。
3. 数据插件是否允许携带 prompt 模板/UI 文案？建议允许，但标记为不可信内容。
4. 插件市场是否需要签名？第一版只做 checksum；发布版再加签名。
5. 完整 `un_like` 的 15 席/5 常任是否作为官方 parliament-pack？建议是，但先跑通微型轨道。

---

## 17. 附：最小 DSH 工具 Schema 草案

```json
{
  "name": "council_meeting_start",
  "description": "启动一次议会会议；立即返回 run_id，会议在后台继续。",
  "parameters": {
    "type": "object",
    "properties": {
      "scenario": { "type": "string", "description": "场景包 id 或工作区路径" },
      "parliament": { "type": "string", "description": "议会包 id 或配置路径" },
      "backend": { "type": "string", "enum": ["deepseek", "dsh-subagent", "scripted"] },
      "maxStepsPerChamber": { "type": "number", "default": 80 }
    },
    "required": ["scenario"],
    "additionalProperties": false
  }
}
```

```json
{
  "name": "council_meeting_status",
  "description": "查询会议当前阶段、草案版本、票数与待用户决定状态。",
  "parameters": {
    "type": "object",
    "properties": { "runId": { "type": "string" } },
    "required": ["runId"],
    "additionalProperties": false
  }
}
```

```json
{
  "name": "council_meeting_decide",
  "description": "对等待用户批准的会议作出最终决定；只能由用户动作触发。",
  "parameters": {
    "type": "object",
    "properties": {
      "runId": { "type": "string" },
      "decision": { "type": "string", "enum": ["approve", "reject", "return"] },
      "reason": { "type": "string" }
    },
    "required": ["runId", "decision"],
    "additionalProperties": false
  }
}
```

---

## 18. 结论

Council 已经具备插件化的天然分层：人物、议会、会议、Agent、纪要各自有清晰边界。下一步不是继续堆功能，而是：

1. 把**数据**先变成插件；
2. 把**后端/策略/渲染**变成稳定契约；
3. 用 **DSH Host 插件 + sidecar** 提供工具与 UI；
4. 保持 Python 内核为唯一会议事实源；
5. 把用户批准做成不可绕过的宿主级动作。

这样既能保留现有 CLI 与 46 个测试，又能在 DSH GUI 中获得可安装、可替换、可审计的议会插件。
