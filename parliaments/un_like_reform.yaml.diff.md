# Parliament Diff

> 1 added, 0 removed, 13 changed

| 路径 | 变化 | 之前 | 之后 |
|---|---|---|---|
| `chambers[standing_council]` | added | | {'id': 'standing_council', 'name': '常任理事会', 'kind': 'working_group', 'seats':... |
| `description` | changed | 联合国式结构：大会负责广泛审议；执行委员会负责紧急/执行事项，15 席、5 常任、9 票门槛、实质事项可否决；宪制会议负责修改自身规则。所有结果最终呈... | 在联合国式双轨结构上，增加一个 9 席常任理事会，负责日常议程与紧急事务；宪制轨道改为“大会 → 常任理事会 → 宪制会议”。该请求模拟“议会通过结构改... |
| `id` | changed | un-like-001 | un-like-reform-001 |
| `name` | changed | 联合国式双轨议会 | 联合国式双轨议会 + 常任理事会 |
| `provenance.authorized_by` | changed | | constitutional_track/final_vote |
| `provenance.based_on_version` | changed | | 0.1 |
| `provenance.created_at` | changed | 2026-11-09T10:22:00+00:00 | 2026-11-09T10:22:01+00:00 |
| `provenance.notes` | changed | 参考联合国大会与安全理事会的制度逻辑，不是对联合国的复制。| 来源：议会关于设立常任理事会的决议。Lead 只负责按决议组装，不自行改变席位、门槛或否决权；差异需呈报用户复核。|
| `provenance.request_id` | changed | un-like-001 | reform-001 |
| `provenance.resolution_id` | changed | | reform-001 |
| `provenance.source` | changed | user_request | parliament_resolution |
| `provenance.user_approved` | changed | False | True |
| `tracks[constitutional].chambers` | changed | ['assembly', 'constitutional'] | ['assembly', 'standing_council', 'constitutional'] |
| `tracks[constitutional].description` | changed | 大会辩论后交宪制会议；2/3 + 常任同意 + 用户批准。| 宪制轨道先经常任理事会，再交宪制会议。|