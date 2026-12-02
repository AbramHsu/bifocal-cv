import json

from app.core.llm import LLMError


class FakeLLM:
    def __init__(self, responses: dict[str, dict | list[dict]]):
        self.responses = {k: (list(v) if isinstance(v, list) else [v]) for k, v in responses.items()}
        self.calls: list[dict] = []

    def _pop(self, stage: str):
        queue = self.responses.get(stage)
        if not queue:
            raise LLMError("fake_missing", f"no fake response for {stage}")
        return queue.pop(0)

    def chat_json(self, system, user, *, stage, session_id=None,
                  prompt_name="", prompt_version="", max_tokens=None):
        self.calls.append({"stage": stage, "system": system, "user": user})
        item = self._pop(stage)
        if item == "not json":
            raise LLMError("invalid_json", "not json")
        return item

    def chat_text(self, system, user, *, stage, session_id=None,
                  prompt_name="", prompt_version="", max_tokens=None) -> str:
        self.calls.append({"stage": stage, "system": system, "user": user})
        item = self._pop(stage)
        if isinstance(item, str):
            return item
        return json.dumps(item, ensure_ascii=False)

    def test_connection(self):
        return "fake-model", 1
