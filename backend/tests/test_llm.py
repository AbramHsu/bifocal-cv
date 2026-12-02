import pytest

from app.core.llm import LLMClient, LLMConfig, LLMError, parse_json_text
from tests.fake_llm import FakeLLM


def test_parses_fenced_json():
    fake = FakeLLM({"x": {"ok": True}})
    assert fake.chat_json("s", "u", stage="x") == {"ok": True}


def test_invalid_json_retries_once_then_raises():
    fake = FakeLLM({"x": ["not json", "not json"]})
    with pytest.raises(LLMError):
        fake.chat_json("s", "u", stage="x")


def test_missing_key_error_is_actionable():
    client = LLMClient(LLMConfig("", "", "", 0.2, 100))
    with pytest.raises(LLMError, match="API key"):
        client.chat_json("s", "u", stage="x")


def test_parse_json_text_accepts_fenced_json():
    assert parse_json_text('```json\n{"ok": true}\n```') == {"ok": True}


def test_parse_json_text_rejects_non_object_json():
    with pytest.raises(LLMError) as excinfo:
        parse_json_text("[1,2]")
    assert excinfo.value.code == "invalid_json"
