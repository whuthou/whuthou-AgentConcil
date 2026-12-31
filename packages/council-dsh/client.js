window.__ModuleLoader__.load({
  id: "@local/council-dsh",
  factory(require) {
    const React = require("react");
    const h = React.createElement;
    const { useCallback, useEffect, useMemo, useRef, useState } = React;

    const API = "/council-api";

    async function apiJson(path, options) {
      const { headers: extraHeaders, ...rest } = options ?? {};
      const response = await fetch(`${API}${path}`, {
        ...rest,
        headers: { "content-type": "application/json", ...(extraHeaders ?? {}) },
      });
      const text = await response.text();
      let data;
      try {
        data = text ? JSON.parse(text) : {};
      } catch {
        data = { error: text };
      }
      if (!response.ok) {
        throw new Error(data?.error ?? `HTTP ${response.status}`);
      }
      return data;
    }

    function badge(text, tone = "idle") {
      const color = {
        idle: "var(--dsw-alias-label-secondary)",
        success: "var(--dsw-alias-state-success-primary)",
        warn: "var(--dsw-alias-state-warn-primary)",
        error: "var(--dsw-alias-state-error-primary)",
        brand: "var(--dsw-alias-brand-primary)",
      }[tone];
      return h(
        "span",
        {
          style: {
            display: "inline-flex",
            alignItems: "center",
            gap: 6,
            borderRadius: 999,
            padding: "2px 8px",
            fontSize: 12,
            lineHeight: "18px",
            color,
            border: `1px solid ${color}`,
            background: "transparent",
            whiteSpace: "nowrap",
          },
        },
        text,
      );
    }

    function phaseTone(phase) {
      if (phase === "completed") return "success";
      if (phase === "awaiting_user") return "warn";
      if (phase === "failed") return "error";
      return "brand";
    }

    function CouncilIcon({ size = 20, active = false }) {
      const color = active ? "var(--dsw-alias-brand-primary)" : "var(--dsw-alias-label-secondary)";
      return h(
        "svg",
        {
          viewBox: "0 0 24 24",
          width: size,
          height: size,
          "aria-hidden": true,
          style: { display: "block" },
        },
        h("path", {
          d: "M4 20h16v-2H6v-3h12V9H6V6h14V4H4v16z",
          fill: color,
        }),
        h("circle", { cx: 12, cy: 12, r: 2.2, fill: "var(--dsw-alias-bg-base)" }),
      );
    }

    function Button({ children, onClick, disabled, tone = "default", title }) {
      const palette = {
        default: { color: "var(--dsw-alias-label-primary, #111827)", border: "var(--dsw-alias-border-l1, #d1d5db)" },
        brand: { color: "#fff", border: "#2563eb", background: "#2563eb" },
        success: { color: "#fff", border: "#16a34a", background: "#16a34a" },
        error: { color: "#fff", border: "#dc2626", background: "#dc2626" },
      }[tone];
      return h(
        "button",
        {
          type: "button",
          title,
          onClick,
          disabled,
          style: {
            border: `1px solid ${palette.border}`,
            background: palette.background ?? "transparent",
            color: palette.color,
            borderRadius: 8,
            padding: "6px 10px",
            cursor: disabled ? "not-allowed" : "pointer",
            opacity: disabled ? 0.55 : 1,
            fontSize: 13,
          },
        },
        children,
      );
    }

    function Input(props) {
      return h("input", {
        ...props,
        style: {
          border: "1px solid var(--dsw-alias-border-l1)",
          background: "var(--dsw-alias-bg-base)",
          color: "var(--dsw-alias-label-primary)",
          borderRadius: 8,
          padding: "6px 8px",
          fontSize: 13,
          minWidth: 0,
          ...(props.style ?? {}),
        },
      });
    }

    function Textarea(props) {
      return h("textarea", {
        ...props,
        rows: props.rows ?? 3,
        style: {
          border: "1px solid var(--dsw-alias-border-l1)",
          background: "var(--dsw-alias-bg-base)",
          color: "var(--dsw-alias-label-primary)",
          borderRadius: 8,
          padding: "6px 8px",
          fontSize: 13,
          minWidth: 0,
          resize: "vertical",
          fontFamily: "inherit",
          ...(props.style ?? {}),
        },
      });
    }

    function RunList({ runs, selected, onSelect }) {
      if (!runs.length) {
        return h("div", { style: { color: "var(--dsw-alias-label-secondary)", fontSize: 13, padding: 12 } }, "还没有会议。先在右侧创建一次。");
      }
      return h(
        "div",
        { style: { display: "flex", flexDirection: "column", gap: 8 } },
        runs.map((run) =>
          h(
            "button",
            {
              key: run.runId,
              type: "button",
              onClick: () => onSelect(run.runId),
              style: {
                textAlign: "left",
                border: `1px solid ${selected === run.runId ? "var(--dsw-alias-brand-primary)" : "var(--dsw-alias-border-l1)"}`,
                background: selected === run.runId ? "var(--dsw-alias-bg-layer-2)" : "var(--dsw-alias-bg-layer-1)",
                color: "var(--dsw-alias-label-primary)",
                borderRadius: 10,
                padding: "10px 12px",
                cursor: "pointer",
              },
            },
            h("div", { style: { display: "flex", justifyContent: "space-between", gap: 8 } },
              h("strong", { style: { fontSize: 13 } }, run.runId),
              badge(run.kind === "multi" ? "跨厅" : "单厅", "idle")),
            run.topic ? h("div", { style: { marginTop: 4, color: "var(--dsw-alias-label-secondary)", fontSize: 12, lineHeight: "17px" } }, run.topic) : null,
            h("div", { style: { marginTop: 6, display: "flex", gap: 6, flexWrap: "wrap" } },
              badge(run.phase ?? "unknown", phaseTone(run.phase)),
              run.outcome ? badge(run.outcome, run.outcome === "adopted" ? "success" : run.outcome === "rejected" ? "error" : "warn") : null),
          ),
        ),
      );
    }

    function EventRow({ event }) {
      const type = event.type ?? "event";
      const payload = event.payload ?? {};
      const actor = event.actor_id ?? event.actor ?? "";
      const text = payload.text ?? payload.choice ?? payload.title ?? payload.motion ?? payload.reason ?? "";
      return h(
        "div",
        { style: { display: "grid", gridTemplateColumns: "84px 1fr", gap: 10, padding: "6px 0", borderTop: "1px solid var(--dsw-alias-border-l1)" } },
        h("span", { style: { color: "var(--dsw-alias-label-secondary)", fontSize: 12 } }, type),
        h("span", { style: { fontSize: 12, lineHeight: "18px" } },
          actor ? h("strong", { style: { marginRight: 6 } }, actor) : null,
          String(text).slice(0, 180)),
      );
    }

    function CouncilPanel() {
      const [runs, setRuns] = useState([]);
      const [selected, setSelected] = useState(null);
      const [detail, setDetail] = useState(null);
      const [error, setError] = useState("");
      const [notice, setNotice] = useState("");
      const [busy, setBusy] = useState(false);
      const [creating, setCreating] = useState(false);
      const [scenario, setScenario] = useState("minimal_agent_demo");
      const [newRunId, setNewRunId] = useState(() => `run-${Date.now().toString(36)}`);
      const [topic, setTopic] = useState("");
      const [background, setBackground] = useState("");
      const [direction, setDirection] = useState("");
      const [position, setPosition] = useState("");
      const [constraints, setConstraints] = useState("");
      const [redLines, setRedLines] = useState("");
      const [draftText, setDraftText] = useState("");
      const [structural, setStructural] = useState(null);
      const [structuralBusy, setStructuralBusy] = useState(false);
      const selectedRef = useRef(null);
      const detailRequest = useRef(null);

      useEffect(() => {
        selectedRef.current = selected;
      }, [selected]);

      const refresh = useCallback(async () => {
        const data = await apiJson("/list");
        setRuns(data.runs ?? []);
        setSelected((current) => current ?? data.runs?.[0]?.runId ?? null);
      }, []);

      const loadDetail = useCallback(async (runId) => {
        if (!runId) return;
        detailRequest.current?.abort();
        const controller = new AbortController();
        detailRequest.current = controller;
        try {
          const data = await apiJson(`/inspect?runId=${encodeURIComponent(runId)}`, {
            signal: controller.signal,
          });
          if (!controller.signal.aborted) setDetail(data);
        } catch (err) {
          if (err?.name === "AbortError") return;
          throw err;
        }
      }, []);

      useEffect(() => {
        let alive = true;
        const tick = async () => {
          try {
            const data = await apiJson("/list");
            if (!alive) return;
            setRuns(data.runs ?? []);
            const current = selectedRef.current ?? data.runs?.[0]?.runId ?? null;
            if (current) await loadDetail(current);
          } catch (err) {
            if (alive) setError(String(err.message ?? err));
          }
        };
        tick();
        const timer = setInterval(tick, 3000);
        return () => {
          alive = false;
          clearInterval(timer);
        };
      }, [loadDetail]);

      useEffect(() => {
        if (!selected) return;
        setStructural(null);
        let alive = true;
        loadDetail(selected).catch((err) => alive && setError(String(err.message ?? err)));
        return () => {
          alive = false;
        };
      }, [selected, loadDetail]);

      const runAction = async (fn) => {
        setBusy(true);
        setError("");
        try {
          await fn();
          await refresh();
          if (selected) await loadDetail(selected);
        } catch (err) {
          setError(String(err.message ?? err));
        } finally {
          setBusy(false);
        }
      };

      const create = async () => {
        setBusy(true);
        setCreating(true);
        setError("");
        setNotice("创建中…");
        try {
          const brief = topic.trim()
            ? {
                topic: topic.trim(),
                background: background.trim(),
                question: topic.trim(),
                direction: direction.trim(),
                position: position.trim(),
                constraints,
                red_lines: redLines,
                draft: draftText,
                structure: scenario,
              }
            : undefined;
          const created = await apiJson("/create", {
            method: "POST",
            body: JSON.stringify({ runId: newRunId, scenario, brief }),
          });
          const id = created?.runId ?? newRunId;
          setSelected(id);
          setNewRunId(`run-${Date.now().toString(36)}`);
          setNotice(`已创建 ${id}`);
          await refresh();
          await loadDetail(id);
        } catch (err) {
          const message = String(err.message ?? err);
          setNotice("");
          setError(message);
        } finally {
          setCreating(false);
          setBusy(false);
        }
      };

      const start = () =>
        runAction(async () => {
          if (!selected) return;
          await apiJson("/start", { method: "POST", body: JSON.stringify({ runId: selected }) });
        });

      const decide = (decision) =>
        runAction(async () => {
          if (!selected) return;
          await apiJson("/decide", {
            method: "POST",
            headers: { "x-council-user-action": "1" },
            body: JSON.stringify({ runId: selected, decision, reason: "用户在 Council 面板作出决定" }),
          });
        });

      const extractStructure = async () => {
        if (!selected) return;
        setStructuralBusy(true);
        setError("");
        setNotice("正在生成结构决议…");
        try {
          const data = await apiJson("/structural/extract", {
            method: "POST",
            body: JSON.stringify({ runId: selected }),
          });
          setStructural(data);
          setNotice("结构决议已生成，请查看 diff 后批准或拒绝");
        } catch (err) {
          setNotice("");
          setError(String(err.message ?? err));
        } finally {
          setStructuralBusy(false);
        }
      };

      const applyStructure = async () => {
        if (!selected || !structural) return;
        if (!window.confirm("确认批准并应用结构变更？这会写入新版本议会配置。")) return;
        setStructuralBusy(true);
        setError("");
        try {
          const data = await apiJson("/structural/apply", {
            method: "POST",
            headers: { "x-council-user-action": "1" },
            body: JSON.stringify({ runId: selected }),
          });
          setNotice(`结构变更已应用：${data.configPath ?? ""}`);
          setStructural(null);
          await loadDetail(selected);
        } catch (err) {
          setError(String(err.message ?? err));
        } finally {
          setStructuralBusy(false);
        }
      };

      const remove = async () => {
        if (!selected) return;
        if (!window.confirm(`确定删除会议 ${selected}？此操作会删除其 runs/ 目录。`)) return;
        setBusy(true);
        setError("");
        try {
          await apiJson("/delete", {
            method: "DELETE",
            body: JSON.stringify({ runId: selected }),
          });
          setSelected(null);
          setDetail(null);
          await refresh();
        } catch (err) {
          setError(String(err.message ?? err));
        } finally {
          setBusy(false);
        }
      };

      const status = detail?.status ?? {};
      const state = detail?.state;
      const multi = detail?.multiState;
      const events = detail?.events ?? [];
      const phase = status.phase ?? "created";
      const canDecide = phase === "awaiting_user";
      const canStructural =
        phase === "completed" && status.outcome === "adopted" && state?.agenda?.[0]?.kind === "meta" && !multi;
      const draft = state?.draft;
      const votes = state?.votes ?? [];

      const draftLines = useMemo(() => {
        const clauses = draft?.clauses ?? multi?.draft?.clauses ?? [];
        return clauses.map((clause, index) =>
          h("div", { key: index, style: { fontSize: 13, lineHeight: "20px", padding: "5px 0", borderTop: index ? "1px solid var(--dsw-alias-border-l1)" : "none" } },
            `${index + 1}. ${clause}`),
        );
      }, [draft, multi]);

      return h(
        "div",
        {
          style: {
            height: "100%",
            overflow: "auto",
            background: "var(--dsw-alias-bg-base)",
            color: "var(--dsw-alias-label-primary)",
            padding: "20px 24px 32px",
            boxSizing: "border-box",
            fontFamily: "var(--dsw-font-family, system-ui, sans-serif)",
          },
        },
        h("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 16, marginBottom: 18 } },
          h("div", null,
            h("h1", { style: { fontSize: 22, margin: 0, fontWeight: 650 } }, "Council 议会"),
            h("p", { style: { margin: "6px 0 0", color: "var(--dsw-alias-label-secondary)", fontSize: 13 } },
              "多 Agent 议会：发言、动议、修正、表决与用户最终裁决。")),
          h(Button, { onClick: () => runAction(refresh), disabled: busy }, "刷新")),
        error ? h("div", { style: { color: "#b91c1c", background: "#fef2f2", border: "1px solid #fca5a5", borderRadius: 8, padding: "8px 10px", marginBottom: 12, fontSize: 13 } }, error) : null,
        h("div", { style: { display: "grid", gridTemplateColumns: "minmax(200px, 280px) minmax(0, 1fr)", gap: 18, alignItems: "start" } },
          h("section", { style: { border: "1px solid var(--dsw-alias-border-l1)", borderRadius: 12, background: "var(--dsw-alias-bg-layer-1)", padding: 12 } },
            h("h2", { style: { fontSize: 13, margin: "0 0 10px", color: "var(--dsw-alias-label-secondary)", fontWeight: 600 } }, "会议列表"),
            h(RunList, { runs, selected, onSelect: setSelected })),
          h("section", { style: { display: "flex", flexDirection: "column", gap: 16, minWidth: 0 } },
            h("div", { style: { border: "1px solid var(--dsw-alias-border-l1)", borderRadius: 12, background: "var(--dsw-alias-bg-layer-1)", padding: 14 } },
              h("h2", { style: { fontSize: 13, margin: "0 0 10px", color: "var(--dsw-alias-label-secondary)", fontWeight: 600 } }, "创建会议"),
              h("div", { style: { display: "flex", gap: 8, flexWrap: "wrap" } },
                h(Input, { value: newRunId, onChange: (e) => setNewRunId(e.target.value), placeholder: "run id", style: { width: 150 } }),
                h(Input, { value: scenario, onChange: (e) => setScenario(e.target.value), placeholder: "scenario package", style: { flex: "1 1 220px" } }),
                h("button", {
                  type: "button",
                  onClick: create,
                  disabled: creating,
                  title: "创建会议",
                  style: {
                    border: "1px solid #2563eb",
                    background: "#2563eb",
                    color: "#ffffff",
                    borderRadius: 8,
                    padding: "6px 14px",
                    cursor: creating ? "not-allowed" : "pointer",
                    opacity: creating ? 0.6 : 1,
                    fontSize: 13,
                    fontWeight: 600,
                    whiteSpace: "nowrap",
                  },
                }, creating ? "创建中…" : "创建会议")),
              notice ? h("div", { style: { color: "#166534", background: "#f0fdf4", border: "1px solid #86efac", borderRadius: 8, padding: "6px 10px", marginTop: 8, fontSize: 12 } }, notice) : null,
              h("details", { style: { marginTop: 10, borderTop: "1px solid var(--dsw-alias-border-l1)", paddingTop: 8 } },
                h("summary", { style: { cursor: "pointer", color: "var(--dsw-alias-label-secondary)", fontSize: 12 } },
                  "议题简报（可选；topic 留空则沿用模板剧本）"),
                h("div", { style: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 8, marginTop: 8 } },
                  h("label", { style: { fontSize: 12, display: "flex", flexDirection: "column", gap: 4 } }, "议题",
                    h(Input, { value: topic, onChange: (e) => setTopic(e.target.value), placeholder: "例如：是否批准某州独立公投？" })),
                  h("label", { style: { fontSize: 12, display: "flex", flexDirection: "column", gap: 4 } }, "约束（换行或分号分隔）",
                    h(Input, { value: constraints, onChange: (e) => setConstraints(e.target.value), placeholder: "预算上限；不得违反宪法" })),
                  h("label", { style: { fontSize: 12, display: "flex", flexDirection: "column", gap: 4 } }, "红线",
                    h(Input, { value: redLines, onChange: (e) => setRedLines(e.target.value), placeholder: "不接受分裂；不接受无限期授权" })),
                  h("label", { style: { fontSize: 12, display: "flex", flexDirection: "column", gap: 4, gridColumn: "1 / -1" } }, "背景",
                    h(Textarea, { value: background, onChange: (e) => setBackground(e.target.value), placeholder: "事实、背景、当前争议" })),
                  h("label", { style: { fontSize: 12, display: "flex", flexDirection: "column", gap: 4 } }, "议会工作方向",
                    h(Textarea, { value: direction, onChange: (e) => setDirection(e.target.value), placeholder: "希望议会重点讨论什么" })),
                  h("label", { style: { fontSize: 12, display: "flex", flexDirection: "column", gap: 4 } }, "你的初步意见",
                    h(Textarea, { value: position, onChange: (e) => setPosition(e.target.value), placeholder: "你的立场/偏好，供议员参考" })),
                  h("label", { style: { fontSize: 12, display: "flex", flexDirection: "column", gap: 4, gridColumn: "1 / -1" } }, "初始草案（可选；留空则按简报生成占位草案）",
                    h(Textarea, { value: draftText, onChange: (e) => setDraftText(e.target.value), rows: 4, placeholder: "每行一条；也可以先留空，由议会修正" }))))),
            selected
              ? h("div", { style: { border: "1px solid var(--dsw-alias-border-l1)", borderRadius: 12, background: "var(--dsw-alias-bg-layer-1)", padding: 16 } },
                  h("div", { style: { display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap" } },
                    h("div", null,
                      h("h2", { style: { margin: 0, fontSize: 18 } }, status.topic ?? state?.topic ?? selected),
                      h("div", { style: { marginTop: 8, display: "flex", gap: 6, flexWrap: "wrap" } },
                        badge(phase, phaseTone(phase)),
                        status.kind === "multi" ? badge("跨厅", "brand") : null,
                        status.outcome ? badge(status.outcome, status.outcome === "adopted" ? "success" : status.outcome === "rejected" ? "error" : "warn") : null,
                        status.stage ? badge(`stage ${status.stage}`) : null,
                        status.draftVersion != null ? badge(`draft v${status.draftVersion}`) : null)),
                    h("div", { style: { display: "flex", gap: 8, flexWrap: "wrap" } },
                      h(Button, { onClick: start, disabled: busy || phase !== "created" }, "启动"),
                      h(Button, { onClick: () => window.open(`${API}/minutes?runId=${encodeURIComponent(selected)}`, "_blank") }, "纪要"),
                      h(Button, { tone: "error", onClick: remove, disabled: busy }, "删除"))),
                  canDecide
                    ? h("div", { style: { marginTop: 12, padding: 10, border: "1px solid var(--dsw-alias-state-warn-primary)", borderRadius: 10, display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" } },
                        h("strong", { style: { fontSize: 13 } }, "等待用户裁决"),
                        h(Button, { tone: "success", onClick: () => decide("approve"), disabled: busy }, "批准"),
                        h(Button, { tone: "error", onClick: () => decide("reject"), disabled: busy }, "拒绝"),
                        h(Button, { onClick: () => decide("return"), disabled: busy }, "退回"))
                    : null,
                  canStructural
                    ? h("div", { style: { marginTop: 12, padding: 10, border: "1px solid var(--dsw-alias-border-l1)", borderRadius: 10 } },
                        h("div", { style: { display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" } },
                          h("strong", { style: { fontSize: 13 } }, "结构变更"),
                          h(Button, { onClick: extractStructure, disabled: busy || structuralBusy || !selected }, structuralBusy ? "生成中…" : "生成结构决议"),
                          structural ? h(Button, { onClick: () => setStructural(null), disabled: structuralBusy }, "放弃预览") : null),
                        structural
                          ? h("div", { style: { marginTop: 10 } },
                              h("div", { style: { fontSize: 12, color: "var(--dsw-alias-label-secondary)", marginBottom: 4 } }, "变更项"),
                              (structural.resolution?.changes ?? []).map((change, index) =>
                                h("div", { key: index, style: { fontSize: 12, lineHeight: "18px" } },
                                  `${index + 1}. ${change.target} · ${change.operation} · ${JSON.stringify(change.value)}`)),
                              h("div", { style: { fontSize: 12, color: "var(--dsw-alias-label-secondary)", marginTop: 8, marginBottom: 4 } }, "Diff"),
                              h("pre", { style: { margin: 0, padding: 8, background: "var(--dsw-alias-bg-layer-2)", borderRadius: 8, fontSize: 11, whiteSpace: "pre-wrap", maxHeight: 260, overflow: "auto" } }, structural.diffMarkdown ?? ""),
                              h("div", { style: { marginTop: 8, display: "flex", gap: 8 } },
                                h(Button, { tone: "success", onClick: applyStructure, disabled: structuralBusy }, "批准并应用"),
                                h(Button, { tone: "error", onClick: () => setStructural(null), disabled: structuralBusy }, "拒绝")))
                          : null)
                    : null,
                  h("div", { style: { marginTop: 14, display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: 14 } },
                    h("div", null,
                      h("h3", { style: { fontSize: 13, margin: "0 0 6px", color: "var(--dsw-alias-label-secondary)" } }, "草案"),
                      draftLines.length ? draftLines : h("div", { style: { fontSize: 13, color: "var(--dsw-alias-label-secondary)" } }, "尚无草案")),
                    h("div", null,
                      h("h3", { style: { fontSize: 13, margin: "0 0 6px", color: "var(--dsw-alias-label-secondary)" } }, "表决"),
                      votes.length
                        ? h("div", { style: { display: "flex", flexDirection: "column", gap: 6 } },
                            votes.slice(-8).map((vote) =>
                              h("div", { key: vote.id, style: { display: "flex", justifyContent: "space-between", gap: 8, fontSize: 12, borderTop: "1px solid var(--dsw-alias-border-l1)", paddingTop: 6 } },
                                h("span", null, `${vote.target_type}:${vote.target_id}`),
                                h("span", { style: { color: vote.passed ? "var(--dsw-alias-state-success-primary)" : "var(--dsw-alias-state-error-primary)" } },
                                  `${vote.yes}/${vote.no}/${vote.abstain}${vote.vetoed ? " veto" : ""}`))))
                        : h("div", { style: { fontSize: 13, color: "var(--dsw-alias-label-secondary)" } }, "尚无表决")),
                    multi
                      ? h("div", null,
                          h("h3", { style: { fontSize: 13, margin: "0 0 6px", color: "var(--dsw-alias-label-secondary)" } }, "议事厅"),
                          h("div", { style: { display: "flex", flexDirection: "column", gap: 6 } },
                            (multi.chamber_runs ?? []).map((run) =>
                              h("div", { key: run.chamber_id, style: { fontSize: 12, borderTop: "1px solid var(--dsw-alias-border-l1)", paddingTop: 6 } },
                                h("strong", null, run.chamber_id), ` · ${run.outcome} · v${run.draft_version} · ${run.yes}/${run.no}${run.vetoed ? " · veto" : ""}`))))
                      : null,
                  h("div", { style: { marginTop: 14 } },
                    h("h3", { style: { fontSize: 13, margin: "0 0 6px", color: "var(--dsw-alias-label-secondary)" } }, "时间线"),
                    events.length
                      ? h("div", null, events.slice(-14).reverse().map((event, index) => h(EventRow, { key: `${event.seq ?? index}-${index}`, event })))
                      : h("div", { style: { fontSize: 13, color: "var(--dsw-alias-label-secondary)" } }, "暂无事件")))
                )
              : h("div", { style: { border: "1px dashed var(--dsw-alias-border-l1)", borderRadius: 12, padding: 24, color: "var(--dsw-alias-label-secondary)", fontSize: 13 } },
                  "选择左侧会议，或先创建一个。")))
      );
    }

    return {
      inject: ["slots"],
      apply(ctx) {
        ctx.slots.inject("sidebar.panellist", () =>
          ctx.slots.register(
            { name: "sidebar.panellist", id: "council", order: 30, label: "Council" },
            CouncilIcon,
          ),
        );
        ctx.slots.inject("main", () =>
          ctx.slots.register({ name: "main", key: "council" }, CouncilPanel),
        );
      },
    };
  },
});
