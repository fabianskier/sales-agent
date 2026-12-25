import json
from collections.abc import Iterator
from typing import Any
from uuid import uuid4

import anthropic
import httpx2
import pytest
from anthropic import Anthropic, DefaultHttpxClient
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from psycopg import Connection

from sales_agent.agent.loop import answer
from sales_agent.agent.tracing import NO_TRACING, SETTINGS, Tracing, connect, tracing_from_env
from sales_agent.business.users import User
from scripted_claude import MODEL, ScriptedClaude, ask_tool, say


class Recorder:
    """A real Langfuse client that keeps the steps in memory instead of sending them."""

    def __init__(self) -> None:
        self.memory = InMemorySpanExporter()
        self.provider = TracerProvider()
        # The library shares one client per key, so each test has its own.
        self.langfuse = connect(f"pk-{uuid4()}", "sk-test", "http://127.0.0.1:9", self.memory, self.provider)
        self.tracing = Tracing(self.langfuse)

    def steps(self) -> dict[str, ReadableSpan]:
        self.langfuse.flush()
        return {span.name: span for span in self.memory.get_finished_spans()}


@pytest.fixture
def recorder() -> Iterator[Recorder]:
    recorder = Recorder()
    yield recorder
    recorder.langfuse.shutdown()


def details(span: ReadableSpan, name: str) -> Any:
    assert span.attributes is not None
    return span.attributes[f"langfuse.observation.{name}"]


def test_a_message_is_a_tree_with_its_calls_and_tools(conn: Connection, lucia: User, recorder: Recorder) -> None:
    claude = ScriptedClaude(ask_tool("lavandina"), say("Hay de 1 L y de 5 L."))

    answer(claude.client(), conn, lucia, MODEL, [], "¿Tenés lavandina?", tracing=recorder.tracing)

    steps = recorder.steps()
    root, call, tool = steps["customer-message"], steps["claude"], steps["search_products"]
    assert root.parent is None
    assert call.parent == tool.parent == root.context
    assert details(root, "input") == "¿Tenés lavandina?"
    assert details(root, "output") == "Hay de 1 L y de 5 L."
    assert "8500" in details(tool, "output")
    assert json.loads(details(call, "usage_details")) == {"input": 1_000, "output": 100}
    assert json.loads(details(call, "cost_details")) == {"total": 0.00015}


def test_steps_from_other_libraries_are_left_out(recorder: Recorder) -> None:
    # What the Anthropic library does on its own. It made every call appear, and cost, twice.
    with recorder.provider.get_tracer("anthropic").start_as_current_span("anthropic.messages.create") as span:
        span.set_attribute("gen_ai.request.model", MODEL)

    assert recorder.steps() == {}


def test_a_failed_call_is_shown_and_still_raised(conn: Connection, lucia: User, recorder: Recorder) -> None:
    transport = httpx2.MockTransport(lambda _: httpx2.Response(529, json={}))
    client = Anthropic(api_key="test", max_retries=0, http_client=DefaultHttpxClient(transport=transport))

    with pytest.raises(anthropic.APIStatusError):
        answer(client, conn, lucia, MODEL, [], "Hola", tracing=recorder.tracing)

    assert not recorder.steps()["claude"].status.is_ok


def test_the_answer_is_the_same_without_tracing(conn: Connection, lucia: User) -> None:
    reply = answer(ScriptedClaude(say("¡Hola!")).client(), conn, lucia, MODEL, [], "Hola", tracing=NO_TRACING)

    assert reply.text == "¡Hola!"


@pytest.mark.parametrize("missing", SETTINGS)
def test_it_is_off_if_a_setting_is_missing(monkeypatch: pytest.MonkeyPatch, missing: str) -> None:
    for name in SETTINGS:
        monkeypatch.setenv(name, "x")
    monkeypatch.delenv(missing)

    assert tracing_from_env() is NO_TRACING
