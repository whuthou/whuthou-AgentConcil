# 模式二方案：最小议会的“优化议会结构”

> 目标：先不碰开放世界执行，只验证“议会能否讨论并改变自己的结构”。
> 结构变更必须经用户批准；议会不能自动生效。
> 状态：最小元议程与人工 diff 已验证；`StructuralResolution` + `ResolutionExecutor` 已实现，自动 diff 可用。

---

## 1. 可行性结论

**可以跑，但当前只完成了“讨论与表决”，没有完成“把决议应用到结构”。**

已用最基本的 minimal 议会真实跑过一次：

```powershell
python -m council meeting auto `
  --scenario configs/meeting_runs/minimal_meta_demo.yaml `
  --out runs/minimal_meta_deepseek `
  --backend deepseek
```

结果：

```text
参与者：议长、书记、汉密尔顿、林肯、曼德拉（3 票）
第一次终止辩论：3:0
修正案：3:0
最终草案：3:0
phase=awaiting_user
```

当前使用独立配置 `parliaments/minimal_meta.yaml`（track `minimal_meta`），不再把 meta 塞进普通 minimal track。  
`validate` 会提示“元议程没有宪制会议”，这是本试点刻意选择：先验证最小结构，后续再决定是否加宪制层。

汉密尔顿提出修正案，把“事实核查员”从简单增设改为：

- 由书记处提名；
- 经议会全体表决确认；
- 固定任期、可连任一次；
- 不参与表决；
- 任命理由、任期、回避情况公开；
- 议会可问责。

纪要：[runs/minimal_meta_deepseek/meeting/minutes.md](runs/minimal_meta_deepseek/meeting/minutes.md)

这证明：

- 最小议会可以跑 meta 议程；
- 可以辩论“自己的结构”；
- 可以修正、表决；
- 会停在用户批准。

但它只是把结构写进**草案文本**，还没有变成可执行的 `ParliamentConfig` 变更。

---

## 2. 当前缺口

| 缺口 | 说明 |
|---|---|
| 结构决议 schema | 草案是自然语言，无法可靠映射到 seats/roles/voting/tracks |
| 结构化变更 | 缺少 `StructuralChange` 的 target/operation/value |
| 结构应用器 | 没有把决议转换成 `ParliamentRequest` / `ParliamentDiff` |
| 用户批准对象 | 现在批准的是草案文本，不是结构 diff |
| 回滚 | 旧配置虽可版本化，但没有决议级回滚 |
| 审计链 | 缺少 resolution → request → diff → new config 的完整链路 |

---

## 3. 最小试点范围

### 只改议会自身

允许的变更：

- 增加/删除程序角色（如 fact_checker）；
- 调整角色职责；
- 调整门槛/法定人数；
- 增加阶段（在引擎支持范围内）；
- 调整 track 的 chamber 顺序（在引擎支持范围内）。

**不允许：**

- 修改用户最终批准权；
- 修改议会自身的权限来源；
- 自动生效；
- 执行代码或任意工具；
- 修改其他插件/系统配置。

### 试点结构

继续使用最小议会：

```text
议长（程序）
书记（程序）
3 名议员（投票）
```

试点议题：

```text
优化议会结构：是否增设事实核查员，并约束结构变更？
```

候选变更：

1. 增加 `fact_checker` 程序角色（不投票）；
2. 结构变更必须附 diff 并经用户批准；
3. 保留旧配置版本，支持回滚。

---

## 4. 数据模型

### 4.1 StructuralResolution

```json
{
  "resolutionId": "struct-001",
  "title": "增设事实核查员并约束结构变更",
  "changes": [
    {
      "target": "chamber.roles",
      "operation": "add",
      "value": {
        "id": "fact_checker",
        "title": "事实核查员",
        "kind": "expert",
        "voting": false,
        "duties": ["核查关键 claim", "标注证据缺口"]
      },
      "rationale": "提高事实核查独立性"
    },
    {
      "target": "userAuthority.finalApproval",
      "operation": "assert",
      "value": true,
      "rationale": "结构变更仍需用户批准"
    }
  ],
  "draftVersion": 1,
  "draftHash": "0b8f8150b557",
  "votes": {"aye": 3, "nay": 0},
  "dissent": [],
  "requiresUserApproval": true
}
```

### 4.2 允许的 target / operation

```text
chamber.roles        add / remove / replace
chamber.seats        set
chamber.voting       set
chamber.stages       add / remove / reorder（受支持阶段）
track.agenda_types   add / remove
track.chambers       set（仅已存在 chamber）
userAuthority.*      assert（只能确认，不能放宽）
```

禁止：

```text
userAuthority.finalApproval = false
remove user gate
arbitrary code
```

### 4.3 应用结果

```text
StructuralResolution
  → ParliamentRequest / overrides
  → assemble()
  → validate_parliament()
  → diff_parliaments(old, new)
  → 用户批准 diff
  → save new version
  → 下一场会议使用新配置
```

---

## 5. 执行器

新增 `ResolutionExecutor`：

```python
class ResolutionExecutor:
    def validate(self, resolution, parliament) -> list[str]: ...
    def to_request(self, resolution, parliament) -> ParliamentRequest: ...
    def apply(self, resolution, parliament, user_approved: bool) -> ParliamentConfig: ...
    def rollback(self, resolution_id: str) -> ParliamentConfig: ...
```

职责：

1. 校验 target/operation 白名单；
2. 校验“不能放宽用户批准权”；
3. 生成 `ParliamentRequest`；
4. `assemble` + `validate`；
5. 生成 diff；
6. 只有 `user_approved=true` 才写新配置；
7. 记录 provenance：`resolution_id`、`authorized_by=user`、`based_on_version`；
8. 保留旧版本和回滚指针。

---

## 6. 流程

```text
1. 用户/议会提出 meta 议程
2. 议会辩论、修正、表决
3. 产出 StructuralResolution（结构化 changes）
4. 系统生成 ParliamentDiff
5. 用户查看 diff，批准/拒绝
6. 批准 → 写新配置版本 → 下一场会议使用
   拒绝 → 保留旧配置
7. 纪要记录 resolution + diff + 用户决定
```

注意：**不是“议会通过就生效”**，而是“议会通过 → 用户批准 diff → 生效”。

---

## 7. 安全与治理

- 用户是宪法性主权者；
- 结构变更必须逐次批准；
- 议会不能修改用户批准权；
- 不能通过结构变更绕过否决/法定人数；
- 所有变更保留旧版本；
- 变更记录进入纪要；
- 结构变更不能执行代码；
- 用户可回滚；
- 失败/非法 resolution 不应用。

---

## 8. 实现阶段

### Phase M1：结构化决议（最小）✅

- `StructuralResolution` schema；
- `StructuralChange` 白名单；
- 示例 resolution；
- 单元测试：允许/禁止的变更。
- 已做：从 meta 会议最终草案自动抽取（`structural_extractor.py`）。

### Phase M2：应用器 ✅

- `ResolutionExecutor`；
- `to_request` / `apply` / `rollback`（previous_config 保留）；
- `assemble` + `validate` + `diff`；
- CLI `structural validate/apply`；
- 已做：Host HTTP 与面板结构决议入口（`/council-api/structural/extract|apply`）。

### Phase M3：真实试点

- 跑 minimal_meta_demo；
- 产出 resolution；
- 用户批准；
- 应用“增加 fact_checker 角色”；
- 用新配置跑一场普通会议；
- 验证回滚。

### Phase M4：扩展

- 席位/门槛/track 变更；
- 多厅结构变更；
- 结构变更后的兼容性检查；
- 面板“结构决议”标签页。

---

## 9. 新 Agent 界面测试计划

建议在一个新的 DSH Agent 会话里做，避免污染当前会话：

1. 调用 `council_advise`，验证模式一工具在新会话可用；
2. 调用 `council_meeting_create` 创建 `minimal_meta_demo`；
3. `council_meeting_start`；
4. `council_meeting_status` 到 `awaiting_user`；
5. 用户批准后，`ResolutionExecutor` 生成新配置；
6. 用新配置再跑一场普通会议，确认 fact_checker 角色存在且不投票；
7. 回滚到旧配置，确认恢复。

---

### 9.1 执行记录（2026-12-14，新 DSH 会话）

在全新 DSH 会话中验证了 Host 工具可见性与“审批 → diff → 新配置 → 复会”链路：

1. `council_advise`：一次真实调用完成（含独立 fact_checker 核查与参谋修正）；
2. `council_meeting_create` 创建 `ui_meta_demo`（`configs/meeting_runs/minimal_meta_demo.yaml`，scripted 后端）；
3. `council_meeting_start` + `council_meeting_status`：跑到 `awaiting_user`（3:0，草案 v1）；
4. `council_meeting_decide` 在无用户批准时被拒绝（`用户未批准 Council 决定：rejected`），会议保持 `awaiting_user`；`parliaments/` 配置哈希不变；
5. 用户在对话中明确批准后，以 `council.bridge decide --decision approve` 记录批准（phase=completed，outcome=adopted）；
6. 结构 diff：新增 `fact_checker` 角色（voting=false、neutrality=true），版本 0.1→0.2；经用户批准后写入 `parliaments/minimal_meta_v2.yaml`，diff 见 `parliaments/minimal_meta_v2.yaml.diff.md`；
7. 用新配置跑第二场会议 `ui_meta_v2_demo`（`configs/meeting_runs/minimal_meta_v2_demo.yaml`）：跑到 `awaiting_user`（3:0），参与者含事实核查员，四轮表决均无其票。

说明：本记录验证的是 Host 工具与人工路径；当时 `StructuralResolution` / `ResolutionExecutor` 尚未实现，diff 由 Lead 按决议手工组装（request：`configs/parliament_requests/minimal_meta_v2.yaml`）。scripted 后端会把通用“试点评估”修正案写入草案，故 `fact_checker` 条款按议题背景由 Lead 补充，并在 diff 中显式标注。

### 9.2 结构决议执行器（2026-12-14）

已补齐最小实现：

- [council/structural_schema.py](council/structural_schema.py)：`StructuralResolution` / `StructuralChange`；
- [council/structural_executor.py](council/structural_executor.py)：`ResolutionExecutor`；
- `council structural validate` / `council structural apply`；
- 示例决议：[configs/structural_resolutions/minimal_meta_fact_checker.yaml](configs/structural_resolutions/minimal_meta_fact_checker.yaml)；
- 测试：[tests/test_structural.py](tests/test_structural.py)。

校验/安全规则：

- target/operation 白名单；
- 不能关闭 `userAuthority.finalApproval`；
- 必须 `user_approved=True` 才应用；
- 应用前 `validate_parliament`，应用后返回 `ParliamentDiff`；
- 版本自动 `0.1 → 0.2`，并写 `provenance`。

CLI 验证：

```powershell
python -m council structural validate `
  --resolution-file configs/structural_resolutions/minimal_meta_fact_checker.yaml `
  --parliament parliaments/minimal_meta.yaml

python -m council structural apply `
  --resolution-file configs/structural_resolutions/minimal_meta_fact_checker.yaml `
  --parliament parliaments/minimal_meta.yaml `
  --out runs/minimal_meta_v2_test.yaml `
  --user-approved
```

输出 diff 与 `minimal_meta_v2.yaml.diff.md` 一致的方向：新增 `fact_checker` 角色（voting=false、neutrality=true）。

### 9.3 自动抽取与面板入口（2026-12-14）

已把“会议 → 结构决议 → 面板批准”接上：

- [council/structural_extractor.py](council/structural_extractor.py)：从已完成/已通过的 meta 会议最终草案自动抽取 `StructuralResolution`，并做白名单校验；
- Bridge：
  - `python -m council.bridge structural-extract --run <runDir>`；
  - `python -m council.bridge structural-apply --run <runDir> --user-approved`；
- Host HTTP：
  - `POST /council-api/structural/extract`；
  - `POST /council-api/structural/apply`（必须带 `x-council-user-action: 1`）；
- 面板：在已通过且 agenda kind=meta 的会议详情里出现“结构变更”区域，可“生成结构决议”→ 查看 changes/diff → “批准并应用 / 拒绝”。

已实测：

- 对 `runs/ui_meta_demo` 调用 `/structural/extract` 成功返回 resolution + diff；因 scripted 后端把事实核查员条款改写成通用评估条款，抽取结果正确地只包含 `userAuthority.finalApproval`，没有编造 `fact_checker`；
- 对 `runs/minimal_meta_deepseek` 的已通过状态副本调用抽取，能提取 `chamber.roles add fact_checker` + `userAuthority.finalApproval assert`；
- 无 `x-council-user-action: 1` 调用 `/structural/apply` 返回 403；
- 自动抽取必须满足：meta 议程、`phase=completed`、`outcome=adopted`。

### 9.4 ui_meta_demo 实际批准结果与演示修正（2026-12-15）

用户在面板中操作 `ui_meta_demo` 的“生成结构决议 → 批准并应用”后，实际落盘为：

```text
parliaments/minimal_meta_v0.2.yaml
runs/ui_meta_demo/structural_resolution.yaml
parliaments/minimal_meta_v0.2.yaml.diff.md
```

核对结果：

- 会议：`completed / adopted`；
- 新配置：版本 0.1 → 0.2，`provenance.authorized_by=user`、`user_approved=true`；
- 角色：仍只有 speaker / member / clerk，**没有 fact_checker**；
- resolution 只包含 `userAuthority.finalApproval=assert true`；
- 原因：`scripted` 后端的修正案覆盖了草案第 1 条（事实核查员条款），最终草案里已没有“增设事实核查员”的实质内容，抽取器没有编造它；
- 因此这次批准不是执行链路失败，而是演示样本被 scripted 修正案改坏了。旧的 `minimal_meta_v0.2.yaml` 保留为历史，没有追溯修改。

已修正演示场景 `configs/meeting_runs/minimal_meta_demo.yaml` 的条款顺序：把通用“试点评估”条款放到第 1 条，事实核查员移到第 2 条，使 scripted 修正案不再覆盖它。

修正后重新验证：

```text
runs/minimal_meta_scripted_ui
  phase=completed / adopted
  structural_resolution.yaml
    - chamber.roles add fact_checker
    - userAuthority.finalApproval assert true
  new_parliament.yaml
    roles: speaker / member / clerk / fact_checker
```

该场景已同步到 `council/plugins/scenario-official/scenarios/`。

面板 UI 尚未在浏览器中逐项点验（当前无法程序化打开新聊天标签页）；Host 语法、API、批准门槛已验证。

仍待完善：

- 多厅/席位/门槛的完整面板流程（executor 已支持部分 target）；
- 自动抽取结果的人工审阅/修正 UI；
- 结构决议与后续会议的自动关联（目前应用后需要手动选择新配置/新场景）；
- 面板视觉与交互的浏览器验证。

## 10. 结论

- **能做**：最小议会已经可以真实讨论“优化议会结构”，并产出修正案与表决结果；
- **已补齐最小执行器**：`StructuralResolution` + `ResolutionExecutor` 可生成 diff 并应用 `fact_checker` 角色；
- **仍需用户批准**：议会通过 ≠ 自动生效；`--user-approved` / UI 批准是硬门槛；
- 这是模式二最安全、最可控的起点：先让议会改自己，不让它直接改世界；
- 完成这一试点后，再把“世界状态/任务队列/执行反馈”接进来。
