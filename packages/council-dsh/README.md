# Council DSH Host + Client 插件

Phase 3/4/模式一：Host 工具 + Python sidecar + Council Web 面板 + 参谋圆桌。

## 工具

- `council_advise`：参谋圆桌（3 位参谋 + 独立事实核查员 + 修正 + 主席综合）；支持 `evidence` 证据包，核查项引用 `E#`
- `council_meeting_create`：创建 run（写入 `runs/<runId>/run.json`）
- `council_meeting_start`：后台启动 `python -m council.bridge start`
- `council_meeting_status`：查询阶段、票数、草案版本
- `council_meeting_minutes`：读取纪要
- `council_meeting_list`：列出 run
- `council_meeting_decide`：用户批准/拒绝/退回；执行前走 `ctx.approval`

## 配置

`cordis.patch.yml`：

```yaml
config:
  councilRoot: D:/项目/Council
  python: python
  runsDir: runs
  backend: scripted
  maxSteps: 80
```

`backend: scripted` 用于无模型调用的端到端测试；需要真实 Agent 时改为 `deepseek`。

## Client 面板

- 侧栏 `sidebar.panellist` 新增 `Council` 图标；
- 中央 `main` 注册 key `council` 面板；
- 面板通过 `/council-api/*` 调用 Host 路由，再由 Host 调 Python bridge；
- 会议列表、阶段/票数、草案、时间线、跨厅列表、用户裁决按钮；
- 支持删除 run；切换会议时取消旧请求，列表 3s 轮询；
- `approve/reject/return` 按钮会带 `x-council-user-action: 1`，Host 路由拒绝无此头的决定。

安装/更新 Client 后需要刷新页面；若开发时 `pnpm run dev:web` 在运行，可由 HMR 自动重建。

## 验证

安装后：

```powershell
python -m council.bridge create --scenario minimal_agent_demo --out runs/dsh_test --backend scripted
```

或通过 DSH 工具：

```text
council_meeting_create { scenario: "minimal_agent_demo", runId: "dsh-test" }
council_meeting_start { runId: "dsh-test" }
council_meeting_status { runId: "dsh-test" }
```

Host API：

```text
GET  /council-api/list
GET  /council-api/status?runId=...
GET  /council-api/inspect?runId=...
GET  /council-api/minutes?runId=...
POST /council-api/create
POST /council-api/start
POST /council-api/decide   (需要 x-council-user-action: 1)
POST /council-api/structural/extract
POST /council-api/structural/apply   (需要 x-council-user-action: 1)
DELETE /council-api/delete
```
