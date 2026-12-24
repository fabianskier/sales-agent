"""A simulated model for tests. It uses the real SDK with a fake network: nothing leaves this computer."""

import hashlib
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


def sign(request: dict[str, Any], count: int) -> str:
    """Identify everything Claude read before a reply: the instructions, the tools and the first messages."""
    read = [request.get("system"), request.get("tools"), request["messages"][:count]]
    return hashlib.sha256(json.dumps(read, sort_keys=True).encode()).hexdigest()


def reasoning_still_fits(request: dict[str, Any]) -> bool:
    """Like the real API, notice if something changed before a reasoning block that Claude wrote earlier."""
    return all(
        block["signature"] == sign(request, position)
        for position, message in enumerate(request["messages"])
        if isinstance(message["content"], list)
        for block in message["content"]
        if block["type"] == "thinking"
    )


class ScriptedClaude:
    """Give the prepared turns in order and keep every request it receives."""

    def __init__(self, *turns: Turn) -> None:
        self.turns = list(turns)
        self.requests: list[dict[str, Any]] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        self.requests.append(body)
        if not reasoning_still_fits(body):
            error = {"type": "invalid_request_error", "message": "Invalid `signature` in `thinking` block"}
            return httpx2.Response(400, json={"type": "error", "error": error})
        stop, turn = self.turns.pop(0)
        signature = sign(body, len(body["messages"]))
        content = [{**block, "signature": signature} if block["type"] == "thinking" else block for block in turn]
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
