"""A simulated model for tests. It uses the real SDK with a fake network: nothing leaves this computer."""

import json
from typing import Any

import httpx2
from anthropic import Anthropic, DefaultHttpxClient

MODEL = "claude-haiku-5-5"
THINKING = {"type": "thinking", "thinking": "", "signature": "x"}

Turn = tuple[str, list[dict[str, Any]]]


def say(text: str, stop: str = "end_turn") -> Turn:
    return stop, [{"type": "text", "text": text}]


def use_tool(name: str, tool_input: dict[str, Any]) -> Turn:
    return "tool_use", [{"type": "tool_use", "id": "toolu_0", "name": name, "input": tool_input}]


def ask_tool(*searches: str) -> Turn:
    return "tool_use", [THINKING] + [
        {"type": "tool_use", "id": f"toolu_{i}", "name": "search_products", "input": {"text": text}}
        for i, text in enumerate(searches)
    ]


class ScriptedClaude:
    """Give the prepared turns in order and keep every request it receives."""

    def __init__(self, *turns: Turn) -> None:
        self.turns = list(turns)
        self.requests: list[dict[str, Any]] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(json.loads(request.content))
        stop, content = self.turns.pop(0)
        return httpx2.Response(
            200,
            json={
                "id": "msg_test",
                "type": "message",
                "role": "assistant",
                "model": MODEL,
                "content": content,
                "stop_reason": stop,
                "stop_sequence": None,
                "usage": {"input_tokens": 1_000, "output_tokens": 100},
            },
        )

    def client(self) -> Anthropic:
        http_client = DefaultHttpxClient(transport=httpx2.MockTransport(self))
        return Anthropic(api_key="test", max_retries=0, http_client=http_client)
