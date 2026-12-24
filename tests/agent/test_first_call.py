"""These tests use the real SDK with a fake network: nothing leaves this computer and nothing is spent."""

import json
from typing import Any

import httpx2
import pytest
from anthropic import Anthropic, DefaultHttpxClient

from sales_agent.agent import first_call

MODEL = "claude-haiku-5-5"


class FakeApi:
    def __init__(self) -> None:
        self.requests: list[tuple[str, dict[str, Any]]] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append((request.url.path, json.loads(request.content)))
        if request.url.path == "/v1/messages/count_tokens":
            return httpx2.Response(200, json={"input_tokens": 100})
        return httpx2.Response(
            200,
            json={
                "id": "msg_test",
                "type": "message",
                "role": "assistant",
                "model": MODEL,
                "content": [
                    {"type": "thinking", "thinking": "private", "signature": "x"},
                    {"type": "text", "text": "Hola"},
                ],
                "stop_reason": "end_turn",
                "stop_sequence": None,
                "usage": {"input_tokens": 100, "output_tokens": 40},
            },
        )

    def client(self) -> Anthropic:
        http_client = DefaultHttpxClient(transport=httpx2.MockTransport(self))
        return Anthropic(api_key="test", max_retries=0, http_client=http_client)


@pytest.mark.parametrize("answer", ["", "n"])
def test_nothing_is_sent_without_a_yes(answer: str, monkeypatch: pytest.MonkeyPatch) -> None:
    api = FakeApi()
    monkeypatch.setattr("builtins.input", lambda _: answer)

    first_call.run(api.client(), MODEL, "Hola")

    assert [path for path, _ in api.requests] == ["/v1/messages/count_tokens"]


def test_shows_the_reply_and_the_real_cost(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    api = FakeApi()
    monkeypatch.setattr("builtins.input", lambda _: "y")

    first_call.run(api.client(), MODEL, "Hola")

    path, body = api.requests[-1]
    assert path == "/v1/messages"
    assert body["max_tokens"] == first_call.MAX_OUTPUT_TOKENS
    output = capsys.readouterr().out
    assert "Maximum cost (estimate): USD 0.001010" in output
    assert "\nHola\n" in output
    assert "private" not in output
    assert "Real cost: USD 0.000030" in output


def test_missing_key_stops_the_command(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr("sys.argv", ["first-call", "--model", MODEL])

    with pytest.raises(SystemExit, match="ANTHROPIC_API_KEY is missing"):
        first_call.main()
