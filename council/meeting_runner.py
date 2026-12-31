"""自动会议循环：调度 Agent、执行动作、写入状态，直到用户批准或结束。

与手工 `meeting prompt` / `meeting act` 不同，这里由 Python 端按阶段自动选择
下一位行动者，调用后端（DeepSeek API 或测试用 callable），并把动作写回引擎。
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable, Protocol

import yaml

from .meeting_agent import (
    AgentActionError,
    build_action_prompt,
    parse_scenario_action,
)
from .contracts import Renderer, TallyPolicy
from .meeting_engine import MeetingEngine, MeetingError
from .meeting_minutes import write_run
from .meeting_schema import MeetingScenario, MeetingState, ScenarioAction
from .parliament_assembler import load_parliament
from .persona_registry import PersonaRegistry
from .persona_schema import PersonaCard


class LLMError(ValueError):
    """模型调用失败。"""


class AgentBackend(Protocol):
    def complete(self, prompt: str) -> str: ...


def _load_api_key() -> str:
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if key:
        return key
    home = Path(os.environ.get("DSH_HOME") or (Path.home() / ".dsh"))
    creds_path = home / ".credentials.yaml"
    if not creds_path.exists():
        raise LLMError(f"找不到 DeepSeek 凭证文件: {creds_path}")
    data = yaml.safe_load(creds_path.read_text(encoding="utf-8")) or {}
    key = ((data.get("refs") or {}).get("DEEPSEEK_API_KEY") or "").strip()
    if not key:
        raise LLMError("凭证文件里没有 DEEPSEEK_API_KEY")
    return key


class DeepSeekBackend:
    """最小 OpenAI-compatible chat client；不打印、不持久化 API key。"""

    def __init__(
        self,
        model: str = "deepseek-chat",
        base_url: str = "https://api.deepseek.com",
        temperature: float = 0.4,
        max_tokens: int = 800,
        timeout: int = 90,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.api_key = _load_api_key()

    def complete(self, prompt: str) -> str:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "你是议会模拟中的议员或程序角色。严格按用户要求输出 JSON，不要输出多余解释。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": False,
            "response_format": {"type": "json_object"},
        }
        body = self._post(payload)
        try:
            return body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"模型响应结构异常: {str(body)[:300]}") from exc

    def _post(self, payload: dict) -> dict:
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            # 某些兼容端点不支持 response_format；去掉后重试一次。
            if payload.get("response_format") and exc.code in {400, 422}:
                payload = dict(payload)
                payload.pop("response_format", None)
                return self._post(payload)
            raise LLMError(f"模型 HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise LLMError(f"模型连接失败: {exc}") from exc


class CallableBackend:
    """测试/脚本用：把 prompt 交给一个 callable。"""

    def __init__(self, responder: Callable[[str], str]) -> None:
        self.responder = responder
        self.calls = 0

    def complete(self, prompt: str) -> str:
        self.calls += 1
        return self.responder(prompt)


class MeetingRunner:
    """自动循环调度器。

    调度规则：
    - open / adopt_agenda / close_vote / archive 由程序角色确定性执行；
    - 一般性辩论：每位有表决权议员发言一次，然后动议终止辩论；
    - 全会辩论：提一条修正案，然后动议终止辩论；
    - 表决阶段：每位议员投票，书记/主席收票；
    - 终止辩论连续失败时，重试；超过上限则动议休会。
    """

    def __init__(
        self,
        scenario: MeetingScenario,
        parliament,
        backend: AgentBackend,
        out_dir: Path | str | None = None,
        max_steps: int = 80,
        max_closure_attempts: int = 3,
        tally_policy: TallyPolicy | None = None,
        renderer: Renderer | None = None,
    ) -> None:
        self.scenario = scenario
        self.parliament = parliament
        self.backend = backend
        self.out_dir = Path(out_dir) if out_dir else None
        self.max_steps = max_steps
        self.max_closure_attempts = max_closure_attempts
        self.renderer = renderer
        self.engine = MeetingEngine(scenario, parliament, tally_policy=tally_policy)
        self.personas = PersonaRegistry()
        self.calls: list[dict] = []
        self.steps = 0
        self._stage_key: str | None = None
        self._spoken: set[str] = set()
        self._amendment_attempted = False
        self._motion_index = 0
        self._closure_attempts = 0
        self._closure_note = ""

    # -- 公共入口 -----------------------------------------------------

    def run(self) -> MeetingState:
        while self.engine.state.phase in {"in_session", "awaiting_user"} and self.steps < self.max_steps:
            if self.engine.state.phase == "awaiting_user":
                break
            action = self._next_action()
            if action is None:
                break
            self._apply(action)
            self.steps += 1
            if self.out_dir:
                write_run(self.out_dir / "meeting", self.engine.state, renderer=self.renderer)
        if self.out_dir:
            write_run(self.out_dir / "meeting", self.engine.state, renderer=self.renderer)
            (self.out_dir / "agent_calls.jsonl").write_text(
                "\n".join(json.dumps(call, ensure_ascii=False) for call in self.calls) + "\n",
                encoding="utf-8",
            )
        return self.engine.state

    # -- 调度 ---------------------------------------------------------

    def _next_action(self) -> ScenarioAction | None:
        self._sync_stage()
        state = self.engine.state
        stage = self.engine.stage

        if stage.id in {"call_to_order", "agenda", "archive"}:
            if stage.id == "call_to_order":
                return ScenarioAction(action="open")
            if stage.id == "agenda":
                return ScenarioAction(action="adopt_agenda")
            return ScenarioAction(action="archive")

        if stage.kind in {"debate", "review"}:
            pending = self._pending_motion()
            if pending:
                return self._next_motion_vote_or_close(pending)
            if stage.id in {"general_debate", "executive_review"} and len(self._spoken) < len(self.engine.voting_participants):
                return self._next_speech()
            if stage.id == "plenary_debate" and not self._amendment_attempted:
                self._amendment_attempted = True
                return self._next_amendment()
            if self._closure_attempts >= self.max_closure_attempts:
                return self._next_adjourn()
            return self._next_motion("close_debate", context=self._closure_note)

        if stage.id == "amendment_vote":
            pending = self._pending_amendment()
            if pending:
                return self._next_vote_or_close("amendment")
            return self._next_motion("close_debate")

        if stage.id == "final_vote":
            return self._next_vote_or_close("draft")

        return None

    def _sync_stage(self) -> None:
        key = f"{self.engine.state.stage_index}:{self.engine.stage.id}"
        if key == self._stage_key:
            return
        self._stage_key = key
        self._spoken = set()
        self._amendment_attempted = False
        self._motion_index = 0
        self._closure_attempts = 0
        self._closure_note = ""

    def _pending_motion(self):
        for motion in reversed(self.engine.state.motions):
            if motion.status == "proposed":
                return motion
        return None

    def _pending_amendment(self):
        for amendment in reversed(self.engine.state.amendments):
            if amendment.status == "proposed":
                return amendment
        return None

    def _pending_vote(self, target_type: str, target_id: str | None = None):
        for vote in reversed(self.engine.state.votes):
            if vote.closed or vote.target_type != target_type:
                continue
            if target_id is None or vote.target_id == target_id:
                return vote
        return None

    def _next_speech(self) -> ScenarioAction:
        actor = next(
            (member for member in self.engine.voting_participants if member.id not in self._spoken),
            None,
        )
        if actor is None:
            raise MeetingError("没有可发言的议员")
        self._spoken.add(actor.id)
        return self._ask(actor, "speak", "请就本场议题作一次简短发言（200 字内）。")

    def _next_motion(self, motion_type: str, context: str = "") -> ScenarioAction:
        members = self.engine.voting_participants
        actor = members[self._motion_index % len(members)]
        self._motion_index += 1
        return self._ask(
            actor,
            "move",
            f"请动议 {motion_type}，本轮只输出该动议。",
            motion=motion_type,
            context=context,
        )

    def _next_adjourn(self) -> ScenarioAction:
        return self._next_motion("suspend_meeting")

    def _next_amendment(self) -> ScenarioAction:
        actor = self.engine.voting_participants[0]
        return self._ask(actor, "amend", "请提出一条修正案，只改一条，clause_index 从 0 开始。")

    def _next_motion_vote_or_close(self, motion) -> ScenarioAction:
        return self._next_vote_or_close("motion", context=self._closure_note)

    def _next_vote_or_close(self, target_type: str, context: str = "") -> ScenarioAction:
        vote = self._pending_vote(target_type)
        if vote is None:
            # 第一票由议员投出时创建 VoteRecord
            voter = self.engine.voting_participants[0]
            return self._ask(voter, "vote", f"请对当前 {target_type} 投出你的票。", target_type=target_type, context=context)
        missing = [member for member in self.engine.voting_participants if member.id not in vote.choices]
        if missing:
            return self._ask(missing[0], "vote", f"请对当前 {target_type} 投出你的票。", target_type=target_type, context=context)
        return ScenarioAction(action="close_vote", target_type=target_type)

    # -- Agent 调用 ---------------------------------------------------

    def _ask(
        self,
        participant,
        expected: str,
        instruction: str,
        motion: str | None = None,
        target_type: str | None = None,
        context: str = "",
    ) -> ScenarioAction:
        persona: PersonaCard | None = None
        if participant.persona_id:
            try:
                persona = self.personas.get(participant.persona_id)
            except Exception:
                persona = None
        prompt = build_action_prompt(self.engine.state, participant.id, persona)
        extra = [
            "",
            "【本轮必须】",
            f"- 只输出一个动作：{expected}",
            f"- {instruction}",
        ]
        if motion:
            extra.append(f"- motion 必须是 {motion}")
        if target_type:
            extra.append(f"- target_type 必须是 {target_type}")
        if context:
            extra.append(f"- 程序说明：{context}")
        prompt += "\n".join(extra)
        last_error = ""
        for attempt in range(2):
            started = time.time()
            text = self.backend.complete(prompt if attempt == 0 else prompt + f"\n\n上一次输出无法使用：{last_error}\n请只输出合法 JSON 动作。")
            try:
                action = parse_scenario_action(text)
            except AgentActionError as exc:
                last_error = str(exc)
                continue
            action.actor = participant.id
            if action.action != expected:
                last_error = f"需要 action={expected}，实际 {action.action}"
                continue
            if expected == "move" and motion and action.motion != motion:
                last_error = f"需要 motion={motion}，实际 {action.motion}"
                continue
            self.calls.append(
                {
                    "actor": participant.id,
                    "stage": self.engine.state.stage_id,
                    "expected": expected,
                    "prompt": prompt,
                    "response": text,
                    "action": action.model_dump(exclude_none=True),
                    "seconds": round(time.time() - started, 2),
                }
            )
            return action
        raise MeetingError(f"{participant.id} 未能产生合法 {expected} 动作：{last_error}")

    # -- 执行与统计 ---------------------------------------------------

    def _apply(self, action: ScenarioAction) -> None:
        self.engine.execute(action)
        if action.action == "close_vote" and action.target_type == "motion":
            self._maybe_count_failed_closure()

    def _maybe_count_failed_closure(self) -> None:
        if not self.engine.state.votes:
            return
        vote = self.engine.state.votes[-1]
        if vote.target_type != "motion" or not vote.closed:
            return
        # 只有终止辩论失败才计入重试；其他动议不影响
        motion = next((m for m in self.engine.state.motions if m.id == vote.target_id), None)
        if motion and motion.type == "close_debate" and not vote.passed:
            self._closure_attempts += 1
            self._closure_note = (
                "上一次终止辩论未通过。动议方承诺：所有已提交修正案将优先表决；"
                "本次仅终止辩论，不是对草案本身的最终表决。请据此重新考虑。"
            )
        elif motion and motion.type == "close_debate" and vote.passed:
            self._closure_attempts = 0
            self._closure_note = ""


def run_automatic(
    scenario_path: Path | str,
    out_dir: Path | str,
    model: str = "deepseek-chat",
    max_steps: int = 80,
) -> MeetingState:
    scenario_path = Path(scenario_path)
    scenario = MeetingScenario.model_validate(yaml.safe_load(scenario_path.read_text(encoding="utf-8")))
    parliament_path = Path(scenario.parliament)
    for candidate in (parliament_path, scenario_path.parent / scenario.parliament, scenario_path.parent.parent / scenario.parliament):
        if candidate.exists():
            parliament_path = candidate
            break
    parliament = load_parliament(parliament_path)
    backend = DeepSeekBackend(model=model)
    runner = MeetingRunner(scenario, parliament, backend, out_dir=Path(out_dir), max_steps=max_steps)
    return runner.run()
