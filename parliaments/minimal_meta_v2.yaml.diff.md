# Parliament Diff

> 1 added, 0 removed, 10 changed

| 路径 | 变化 | 之前 | 之后 |
|---|---|---|---|
| `chambers[plenary].roles[fact_checker]` | added | | {'id': 'fact_checker', 'title': '事实核查员', 'kind': 'verification', 'count': 1, ... |
| `description` | changed | 最小议会讨论自身结构；结构变更须经用户批准，不能自动生效。| 最小议会讨论自身结构（v0.2）：在全体会议角色中增设一名中立事实核查员（不参与表决）；结构变更须先出 diff 并经用户批准；保留旧配置版本以支持回滚。|
| `provenance.authorized_by` | changed | | user |
| `provenance.based_on_version` | changed | | 0.1 |
| `provenance.created_at` | changed | 2026-12-11T11:14:38+00:00 | 2026-12-14T08:19:10+00:00 |
| `provenance.notes` | changed | 模式二最小元议程试点。| 来源：runs/ui_meta_demo 元议程草案 v1（条款 2：结构变更须先出 diff 并经用户批准；条款 3：保留旧配置版本、支持回滚）。fa... |
| `provenance.request_id` | changed | minimal-meta-001 | struct-meta-001 |
| `provenance.resolution_id` | changed | | struct-meta-001 |
| `provenance.source` | changed | user_request | parliament_resolution |
| `provenance.user_approved` | changed | False | True |
| `version` | changed | 0.1 | 0.2 |