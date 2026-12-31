# Research workspace

这个目录用于“Lead 发模板 → 子 agent 研究 → Lead 校验合并”的人物研究流程。

```text
research/
├── specs/       # python -m council persona spec 生成的研究模板
├── schemas/     # PersonaDossier JSON Schema
└── dossiers/    # 子 agent 返回的研究档案（需自行创建/保存）
```

## 工作流

```powershell
# 1. 生成研究模板
python -m council persona spec `
  --request configs/persona_requests/lincoln.yaml `
  --out research/specs/lincoln.yaml

# 2. 把模板发给子 agent；子 agent 返回 PersonaDossier YAML
#    保存到 research/dossiers/lincoln.yaml

# 3. 校验并合并为人物内核
python -m council persona merge `
  --spec research/specs/lincoln.yaml `
  --dossier research/dossiers/lincoln.yaml `
  --out research/merged/lincoln.yaml
```

合并结果先写到 `research/merged/`，人工复核后再放进 `council/data/personas/`。

## PersonaDossier 形状

```yaml
- spec_id: lincoln-research-v1
  persona_id: lincoln
  status: complete            # draft | needs_user | complete
  identity:
    full_name: 亚伯拉罕·林肯
    era: 1809-1865
    nationality: 美国
    roles: [律师, 第十六任总统]
    faction: 共和党（林肯派）
    context: ...
    bio: ...
  source_canon:
    - id: s1
      title: 分裂之家演说
      author: 亚伯拉罕·林肯
      year: "1858"
      kind: primary            # primary | secondary | critical | reference | other
      url: https://...
      citation: Springfield, 1858-06-16
      reliability: high        # high | medium | low | unknown
      notes: ...
  quotes:
    - quote: "A house divided against itself cannot stand."
      source_id: s1
      context: 1858 House Divided Speech
      interpretation: ...
      fidelity: documented     # documented | inferred | contested | unknown
  worldview:
    core_values: [联邦, 自由, 法治, 审慎, 仁慈]
    beliefs:
      - topic: 联邦优先
        statement: ...
        fidelity: documented
        source_ids: [s1, s2]
    view_of_power: ...
    view_of_human_nature: ...
    view_of_change: ...
    intellectual_tradition: ...
  decision_heuristics:
    questions: [...]
    evidence_preferences: [...]
    risk_attitude: ...
    time_horizon: ...
    compromise_style: ...
    decision_speed: ...
    uncertainty_style: ...
  rhetoric:
    tone: ...
    pace: ...
    devices: [...]
    tics: [...]
    address: ...
    sample_lines: [...]
  tensions:
    - title: ...
      description: ...
      fidelity: contested
      source_ids: [s1, s6]
  blind_spots: [...]
  red_lines: [...]
  era_horizon: ...
  fidelity:
    documented: [...]
    inferred: [...]
    contested: [...]
    era_horizon: ...
    confidence: high
    curator_notes: ...
  open_questions: [...]
  curator_notes: ...
```

## 质量底线

- 每个 `documented` 信念都要有 `source_ids`。
- 所有 `source_ids` 必须存在于 `source_canon`。
- 直接引文必须绑定 `source_id` 和上下文，不能编造。
- 至少一手来源 2 个（深研 3 个）、二手/批评研究 2 个（深研）。
- 明确 `era_horizon`。
- `status: needs_user` 时，先问用户，不要直接合并。
- 涉及在世人物、现实政治评价或严重争议时，先让用户决定是否继续。

## 研究模板里的要求

`python -m council persona spec` 会根据 `priority: light|deep` 生成不同来源要求：

- **light**：至少 2 个一手来源、1 个二手研究、1 个批评性视角。
- **deep**：至少 3 个一手来源、2 个二手研究、1 个批评性视角。

模板还包含研究问题、保真规则和免责声明；子 agent 应逐条回答，而不是只写一段传记。
