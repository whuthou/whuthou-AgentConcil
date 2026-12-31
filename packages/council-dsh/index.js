import path from "node:path";

/**
 * Council Host 插件：工具 -> Python sidecar（council.bridge）。
 * 不在 JS 里复制会议状态机；所有会议事实仍由 Python 内核写入 runs/。
 */

export const inject = ["tools", "subprocess", "webServer"];

const RUN_ID_RE = /^[A-Za-z0-9._-]+$/;

function textOutput() {
  return {
    schema: { type: "object", additionalProperties: true },
    render(_args, value) {
      const text = typeof value === "string" ? value : JSON.stringify(value, null, 2);
      return [{ type: "text", text }];
    },
  };
}

function tool(name, description, parameters, execute, timeoutMs) {
  return { name, description, parameters, output: textOutput(), execute, ...(timeoutMs ? { timeoutMs } : {}) };
}

export function apply(ctx, config = {}) {
  const root = path.resolve(config.councilRoot ?? process.cwd());
  const python = config.python ?? "python";
  const runsDir = config.runsDir ?? "runs";
  const defaultBackend = config.backend ?? "scripted";
  const maxSteps = Number(config.maxSteps ?? 80);
  const running = new Map();
  const env = {
    ...process.env,
    PYTHONPATH: [root, process.env.PYTHONPATH].filter(Boolean).join(path.delimiter),
  };

  function runDir(runId) {
    if (!RUN_ID_RE.test(runId)) {
      throw new Error(`非法 runId: ${runId}（只允许字母、数字、点、下划线、短横线）`);
    }
    return path.resolve(root, runsDir, runId);
  }

  function spawnBridge(args, { collect = true, signal } = {}) {
    const stdio = collect
      ? {
          stdin: "ignore",
          stdout: { maxBytes: 1_000_000 },
          stderr: { maxBytes: 1_000_000 },
        }
      : { stdin: "ignore", stdout: "inherit", stderr: "inherit" };
    return ctx.subprocess.spawn({
      argv: [python, "-m", "council.bridge", ...args],
      cwd: root,
      env,
      stdio,
      graceMs: 5_000,
      signal,
    });
  }

  async function bridgeJson(args, exec) {
    const handle = spawnBridge(args, { collect: true, signal: exec?.signal });
    const outcome = await handle.done;
    const stdout = handle.collected.stdout?.readFrom(0)?.text ?? "";
    const stderr = handle.collected.stderr?.readFrom(0)?.text ?? "";
    if (outcome.exitCode !== 0) {
      throw new Error(`council bridge 失败 (exit ${outcome.exitCode}): ${stderr || stdout || "无输出"}`);
    }
    try {
      return JSON.parse(stdout);
    } catch (error) {
      throw new Error(`council bridge 返回非 JSON: ${stdout.slice(0, 500)}`);
    }
  }

  async function bridgeText(args, exec) {
    const handle = spawnBridge(args, { collect: true, signal: exec?.signal });
    const outcome = await handle.done;
    const stdout = handle.collected.stdout?.readFrom(0)?.text ?? "";
    const stderr = handle.collected.stderr?.readFrom(0)?.text ?? "";
    if (outcome.exitCode !== 0) {
      throw new Error(`council bridge 失败 (exit ${outcome.exitCode}): ${stderr || "无输出"}`);
    }
    return stdout;
  }

  function startBackground(args) {
    const handle = spawnBridge(args, { collect: false });
    handle.done
      .then((outcome) => {
        if (outcome.exitCode !== 0) {
          ctx.logger?.error?.(`council meeting 结束，exit=${outcome.exitCode}`);
        }
      })
      .catch((error) => ctx.logger?.error?.(`council meeting 进程失败: ${error}`));
    return handle;
  }

  async function readJson(req, limit = 1_000_000) {
    const chunks = [];
    let total = 0;
    for await (const chunk of req) {
      total += chunk.length;
      if (total > limit) throw new Error("请求体过大");
      chunks.push(Buffer.from(chunk));
    }
    if (!chunks.length) return {};
    return JSON.parse(Buffer.concat(chunks).toString("utf8"));
  }

  function sendJson(res, status, data) {
    const body = JSON.stringify(data);
    res.writeHead(status, {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
    });
    res.end(body);
  }

  function sendText(res, status, text, contentType = "text/plain; charset=utf-8") {
    res.writeHead(status, { "content-type": contentType, "cache-control": "no-store" });
    res.end(text);
  }

  async function handleApi(req, res) {
    try {
      const url = new URL(req.url ?? "/", "http://localhost");
      const pathname = url.pathname;
      const method = req.method ?? "GET";
      if (method === "GET" && pathname === "/council-api/list") {
        sendJson(res, 200, await bridgeJson(["list", "--runs", path.resolve(root, runsDir)]));
        return;
      }
      if (method === "GET" && pathname === "/council-api/client-graph") {
        const clientModules = ctx.get("clientModules");
        sendJson(res, 200, { graph: clientModules?.graph?.() ?? null });
        return;
      }
      if (method === "DELETE" && pathname === "/council-api/delete") {
        const body = await readJson(req);
        const runId = String(body.runId ?? "");
        if (!runId) return sendJson(res, 400, { error: "missing runId" });
        sendJson(res, 200, await bridgeJson(["delete", "--run", runDir(runId)]));
        return;
      }
      if (method === "POST" && pathname === "/council-api/structural/extract") {
        const body = await readJson(req);
        const runId = String(body.runId ?? "");
        if (!runId) return sendJson(res, 400, { error: "missing runId" });
        sendJson(res, 200, await bridgeJson(["structural-extract", "--run", runDir(runId)]));
        return;
      }
      if (method === "POST" && pathname === "/council-api/structural/apply") {
        if (req.headers["x-council-user-action"] !== "1") {
          return sendJson(res, 403, { error: "结构变更必须由用户批准" });
        }
        const body = await readJson(req);
        const runId = String(body.runId ?? "");
        if (!runId) return sendJson(res, 400, { error: "missing runId" });
        sendJson(
          res,
          200,
          await bridgeJson(["structural-apply", "--run", runDir(runId), "--user-approved"]),
        );
        return;
      }
      if (method === "GET" && pathname === "/council-api/status") {
        const runId = url.searchParams.get("runId");
        if (!runId) return sendJson(res, 400, { error: "missing runId" });
        sendJson(res, 200, await bridgeJson(["status", "--run", runDir(runId)]));
        return;
      }
      if (method === "GET" && pathname === "/council-api/inspect") {
        const runId = url.searchParams.get("runId");
        if (!runId) return sendJson(res, 400, { error: "missing runId" });
        sendJson(res, 200, await bridgeJson(["inspect", "--run", runDir(runId)]));
        return;
      }
      if (method === "GET" && pathname === "/council-api/minutes") {
        const runId = url.searchParams.get("runId");
        if (!runId) return sendJson(res, 400, { error: "missing runId" });
        sendText(res, 200, await bridgeText(["minutes", "--run", runDir(runId)]), "text/markdown; charset=utf-8");
        return;
      }
      if (method === "POST" && pathname === "/council-api/create") {
        const body = await readJson(req);
        const runId = String(body.runId ?? "");
        const scenario = String(body.scenario ?? "");
        if (!runId || !scenario) return sendJson(res, 400, { error: "runId 和 scenario 必填" });
        const dir = runDir(runId);
        const data = await bridgeJson([
          "create",
          "--scenario",
          scenario,
          ...(body.brief ? ["--brief-json", JSON.stringify(body.brief)] : []),
          "--out",
          dir,
          "--run-id",
          runId,
          "--backend",
          String(body.backend ?? defaultBackend),
          "--model",
          String(body.model ?? "deepseek-chat"),
          "--tally-policy",
          String(body.tallyPolicy ?? "default"),
          "--renderer",
          String(body.renderer ?? "markdown"),
          "--max-steps",
          String(Number(body.maxSteps ?? maxSteps)),
        ]);
        sendJson(res, 200, data);
        return;
      }
      if (method === "POST" && pathname === "/council-api/start") {
        const body = await readJson(req);
        const runId = String(body.runId ?? "");
        if (!runId) return sendJson(res, 400, { error: "missing runId" });
        const dir = runDir(runId);
        if (running.has(runId)) return sendJson(res, 200, { runId, phase: "already-running" });
        running.set(runId, startBackground(["start", "--run", dir]));
        sendJson(res, 200, { runId, phase: "starting" });
        return;
      }
      if (method === "POST" && pathname === "/council-api/decide") {
        if (req.headers["x-council-user-action"] !== "1") {
          return sendJson(res, 403, { error: "决定必须由用户按钮触发" });
        }
        const body = await readJson(req);
        const runId = String(body.runId ?? "");
        const decision = String(body.decision ?? "");
        if (!runId || !["approve", "reject", "return"].includes(decision)) {
          return sendJson(res, 400, { error: "runId/decision 非法" });
        }
        sendJson(
          res,
          200,
          await bridgeJson([
            "decide",
            "--run",
            runDir(runId),
            "--decision",
            decision,
            "--reason",
            String(body.reason ?? ""),
          ]),
        );
        return;
      }
      sendJson(res, 404, { error: "unknown council api route" });
    } catch (error) {
      sendJson(res, 500, { error: String(error?.message ?? error) });
    }
  }

  const tools = [
    tool(
      "council_advise",
      "调用 Council 参谋圆桌：多位参谋独立判断，独立事实核查员核查关键 claim，核查结果回灌参谋修正，最后主席综合。用于重要/抽象决策，不代替主 Agent 做最终决定。若主 Agent 已用 web_search/read 取得材料，请放入 evidence；核查员会引用证据编号。",
      {
        type: "object",
        properties: {
          question: { type: "string", description: "要参谋团回答的决策问题" },
          context: { type: "string", description: "背景、材料、已知事实；越具体越好" },
          options: { type: "array", items: { type: "string" }, description: "可选方案" },
          constraints: { type: "array", items: { type: "string" }, description: "约束条件" },
          personas: {
            type: "array",
            items: { type: "string" },
            description: "参谋人物 id；默认 hamilton/lincoln/mandela",
          },
          stakes: { type: "string", enum: ["low", "medium", "high"], description: "决策风险级别" },
          desiredOutput: { type: "string", description: "期望输出，默认 recommendation" },
          timeBudgetSeconds: { type: "number", description: "时间预算（秒）" },
          evidence: {
            type: "array",
            description: "外部证据包（主 Agent 先用 web_search/read 获取）；核查员会引用 E# 编号",
            items: {
              type: "object",
              properties: {
                title: { type: "string" },
                url: { type: "string" },
                snippet: { type: "string" },
                source: { type: "string" },
              },
              required: ["snippet"],
            },
          },
        },
        required: ["question"],
        additionalProperties: false,
      },
      async (args, exec) =>
        bridgeJson(
          [
            "advise",
            "--request-json",
            JSON.stringify({
              question: String(args.question),
              context: String(args.context ?? ""),
              options: args.options ?? [],
              constraints: args.constraints ?? [],
              personas: args.personas ?? ["hamilton", "lincoln", "mandela"],
              stakes: args.stakes ?? "medium",
              desired_output: args.desiredOutput ?? "recommendation",
              time_budget_seconds: Number(args.timeBudgetSeconds ?? 180),
              evidence: args.evidence ?? [],
            }),
          ],
          exec,
        ),
      300000,
    ),
    tool(
      "council_meeting_create",
      "创建一次 Council 议会会议 run；只写 run 元数据，不启动会议。随后用 council_meeting_start 启动。",
      {
        type: "object",
        properties: {
          runId: { type: "string", description: "run 标识，也是 runs/<runId> 目录名" },
          scenario: { type: "string", description: "场景包名或工作区路径" },
          backend: {
            type: "string",
            description: "Agent 后端插件名；默认来自插件配置（默认 scripted）",
          },
          model: { type: "string", description: "模型名，默认 deepseek-chat" },
          tallyPolicy: { type: "string", description: "计票策略插件名，默认 default" },
          renderer: { type: "string", description: "纪要渲染器插件名，默认 markdown" },
          maxSteps: { type: "number", description: "单厅最大动作数，默认 80" },
          brief: {
            type: "object",
            description: "用户议题简报：topic/background/question/direction/position/constraints/red_lines/draft",
            additionalProperties: true,
          },
        },
        required: ["runId", "scenario"],
        additionalProperties: false,
      },
      async (args, exec) =>
        bridgeJson(
          [
            "create",
            "--scenario",
            String(args.scenario),
            ...(args.brief ? ["--brief-json", JSON.stringify(args.brief)] : []),
            "--out",
            runDir(String(args.runId)),
            "--run-id",
            String(args.runId),
            "--backend",
            String(args.backend ?? defaultBackend),
            "--model",
            String(args.model ?? "deepseek-chat"),
            "--tally-policy",
            String(args.tallyPolicy ?? "default"),
            "--renderer",
            String(args.renderer ?? "markdown"),
            "--max-steps",
            String(Number(args.maxSteps ?? maxSteps)),
          ],
          exec,
        ),
    ),
    tool(
      "council_meeting_start",
      "后台启动一个已创建的 Council run；立即返回，会议继续在 sidecar 中运行。用 council_meeting_status 查询进度。",
      {
        type: "object",
        properties: {
          runId: { type: "string", description: "已创建的 run 标识" },
        },
        required: ["runId"],
        additionalProperties: false,
      },
      async (args) => {
        const runId = String(args.runId);
        const dir = runDir(runId);
        if (running.has(runId)) {
          return { runId, phase: "already-running" };
        }
        running.set(runId, startBackground(["start", "--run", dir]));
        return { runId, phase: "starting", out: dir };
      },
    ),
    tool(
      "council_meeting_status",
      "查询 Council run 的当前阶段、草案版本、票数与待用户决定状态。",
      {
        type: "object",
        properties: { runId: { type: "string" } },
        required: ["runId"],
        additionalProperties: false,
      },
      async (args, exec) => bridgeJson(["status", "--run", runDir(String(args.runId))], exec),
    ),
    tool(
      "council_meeting_minutes",
      "读取 Council run 的 Markdown 纪要。",
      {
        type: "object",
        properties: { runId: { type: "string" } },
        required: ["runId"],
        additionalProperties: false,
      },
      async (args, exec) => ({
        runId: String(args.runId),
        markdown: await bridgeText(["minutes", "--run", runDir(String(args.runId))], exec),
      }),
    ),
    tool(
      "council_meeting_list",
      "列出 runs 目录下已有的 Council 会议及其状态。",
      {
        type: "object",
        properties: {},
        additionalProperties: false,
      },
      async (_args, exec) => bridgeJson(["list", "--runs", path.resolve(root, runsDir)], exec),
    ),
    tool(
      "council_meeting_decide",
      "对等待用户批准的 Council run 作最终决定。此操作会先请求用户批准；Agent 不能替用户自行批准。",
      {
        type: "object",
        properties: {
          runId: { type: "string" },
          decision: { type: "string", enum: ["approve", "reject", "return"] },
          reason: { type: "string", description: "用户决定理由，可省略" },
        },
        required: ["runId", "decision"],
        additionalProperties: false,
      },
      async (args, exec) => {
        const approval = ctx.get("approval");
        if (!approval || !exec.agent) {
          throw new Error("council_meeting_decide 需要用户批准，但当前没有 approval 服务或 agent 上下文");
        }
        const outcome = await approval.request({
          agent: exec.agent,
          toolName: "council_meeting_decide",
          callId: exec.callId,
          reason: `Council 最终裁决：${args.decision}（run=${args.runId}）`,
          signal: exec.signal,
        });
        if (outcome !== "allowed-once") {
          throw new Error(`用户未批准 Council 决定：${outcome}`);
        }
        return bridgeJson(
          [
            "decide",
            "--run",
            runDir(String(args.runId)),
            "--decision",
            String(args.decision),
            "--reason",
            String(args.reason ?? ""),
          ],
          exec,
        );
      },
    ),
  ];

  for (const definition of tools) {
    ctx.effect(() => ctx.tools.register(definition));
  }

  const webServer = ctx.get("webServer");
  if (webServer) {
    ctx.effect(() => webServer.register({ kind: "prefix", path: "/council-api", handler: handleApi }));
  }

  ctx.effect(() => () => {
    for (const handle of running.values()) {
      try {
        handle.terminate();
      } catch {
        // ignore teardown errors
      }
    }
    running.clear();
  });
}
