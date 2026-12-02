import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass

from openai import OpenAI


class LLMError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class LLMConfig:
    base_url: str
    api_key: str
    model: str
    temperature: float
    max_tokens: int


@dataclass(frozen=True)
class LLMCall:
    stage: str
    prompt_name: str
    prompt_version: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
    session_id: str | None = None
    error: str | None = None


_FENCE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)


def parse_json_text(text: str) -> dict:
    match = _FENCE.match(text)
    body = match.group(1) if match else text
    try:
        data = json.loads(body)
    except json.JSONDecodeError as exc:
        raise LLMError("invalid_json", f"模型返回的不是合法 JSON：{exc}") from exc
    if not isinstance(data, dict):
        raise LLMError("invalid_json", "模型返回的 JSON 顶层必须是对象")
    return data


class LLMClient:
    def __init__(self, config: LLMConfig, on_call: Callable[[LLMCall], None] | None = None):
        self.config = config
        self.on_call = on_call

    def _client(self) -> OpenAI:
        if not self.config.api_key:
            raise LLMError("missing_api_key", "还没有配置 API key，请到设置页填写")
        return OpenAI(
            base_url=self.config.base_url or None,
            api_key=self.config.api_key,
            timeout=120,
            max_retries=3,
        )

    def chat_json(self, system: str, user: str, *, stage: str, session_id: str | None = None,
                  prompt_name: str = "", prompt_version: str = "",
                  max_tokens: int | None = None) -> dict:
        last_error: LLMError | None = None
        for attempt in range(2):
            started = time.monotonic()
            try:
                response = self._client().chat.completions.create(
                    model=self.config.model,
                    messages=[{"role": "system", "content": system},
                              {"role": "user", "content": user}],
                    temperature=self.config.temperature,
                    max_tokens=max_tokens or self.config.max_tokens,
                    response_format={"type": "json_object"},
                )
                text = response.choices[0].message.content or ""
                data = parse_json_text(text)
                self._record(stage, session_id, prompt_name, prompt_version, response, started)
                return data
            except LLMError as exc:
                last_error = exc
                if attempt == 0 and exc.code == "invalid_json":
                    user = f"上一次输出不是合法 JSON。请只输出 JSON，不要 markdown。\n\n{user}"
                    continue
                raise
            except Exception as exc:
                raise LLMError("llm_request_failed", f"模型调用失败：{exc}") from exc
        raise last_error or LLMError("llm_request_failed", "模型调用失败")

    def chat_text(self, system: str, user: str, *, stage: str, session_id: str | None = None,
                  prompt_name: str = "", prompt_version: str = "") -> str:
        response = self._client().chat.completions.create(
            model=self.config.model,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": user}],
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
        )
        self._record(stage, session_id, prompt_name, prompt_version)
        return response.choices[0].message.content or ""

    def test_connection(self) -> tuple[str, int]:
        started = time.monotonic()
        response = self._client().chat.completions.create(
            model=self.config.model,
            messages=[{"role": "user", "content": "ping"}],
            max_tokens=1,
        )
        return response.model or self.config.model, int((time.monotonic() - started) * 1000)

    def _record(self, stage, session_id, prompt_name, prompt_version, response=None, started=0.0):
        if self.on_call is None:
            return
        usage = getattr(response, "usage", None)
        self.on_call(LLMCall(
            stage=stage, prompt_name=prompt_name, prompt_version=prompt_version,
            model=getattr(response, "model", self.config.model),
            prompt_tokens=getattr(usage, "prompt_tokens", 0) or 0,
            completion_tokens=getattr(usage, "completion_tokens", 0) or 0,
            latency_ms=int((time.monotonic() - started) * 1000) if started else 0,
            session_id=session_id,
        ))
