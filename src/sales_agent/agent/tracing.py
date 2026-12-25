"""Show each conversation in Langfuse as a tree: the customer message, the calls to Claude and the tools.

It is optional and only for people to look at. Spending limits use our own table, never this.
"""

import os
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from typing import Any
from uuid import uuid4

from anthropic.types import MessageParam
from langfuse import Langfuse, propagate_attributes
from langfuse.span_filter import is_langfuse_span
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SpanExporter

from sales_agent.business.users import User

SETTINGS = ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "LANGFUSE_BASE_URL")

# Adds what is known only at the end of a step, such as its output or its cost.
Note = Callable[..., Any]


class Tracing:
    """One conversation. Without a Langfuse client it does nothing."""

    def __init__(self, langfuse: Langfuse | None = None, conversation: str | None = None) -> None:
        self._langfuse = langfuse
        self._conversation = conversation or str(uuid4())

    @contextmanager
    def message(self, user: User, text: str) -> Iterator[Note]:
        if self._langfuse is None:
            yield _ignore
            return
        with (
            propagate_attributes(user_id=str(user.id), session_id=self._conversation),
            self._langfuse.start_as_current_observation(as_type="agent", name="customer-message", input=text) as step,
        ):
            yield step.update

    @contextmanager
    def claude_call(self, model: str, system: str, messages: Sequence[MessageParam]) -> Iterator[Note]:
        if self._langfuse is None:
            yield _ignore
            return
        prompt = [{"role": "system", "content": system}, *messages]
        with self._langfuse.start_as_current_observation(
            as_type="generation", name="claude", model=model, input=prompt
        ) as step:
            yield step.update

    @contextmanager
    def tool(self, name: str, tool_input: Mapping[str, object]) -> Iterator[Note]:
        if self._langfuse is None:
            yield _ignore
            return
        with self._langfuse.start_as_current_observation(as_type="tool", name=name, input=tool_input) as step:
            yield step.update

    def for_conversation(self, conversation: str) -> Tracing:
        """Use the same connection for another conversation. The website has many at once."""
        return Tracing(self._langfuse, conversation)

    def close(self) -> None:
        """Send what is still waiting. Call it before the program ends."""
        if self._langfuse is not None:
            self._langfuse.shutdown()


NO_TRACING = Tracing()


def connect(
    public_key: str,
    secret_key: str,
    base_url: str,
    exporter: SpanExporter | None = None,
    provider: TracerProvider | None = None,
) -> Langfuse:
    """Create the client. The tests use the last two to keep the steps in memory."""
    return Langfuse(
        public_key=public_key,
        secret_key=secret_key,
        base_url=base_url,
        timeout=3,
        # The Anthropic library reports its calls too. With both, each call would appear, and cost, twice.
        should_export_span=is_langfuse_span,
        span_exporter=exporter,
        tracer_provider=provider,
    )


def tracing_from_env() -> Tracing:
    """Turn it on only if every setting is there: without the address, the library would send the chats to the cloud."""
    public_key, secret_key, base_url = (os.environ.get(name) for name in SETTINGS)
    if not (public_key and secret_key and base_url):
        return NO_TRACING
    return Tracing(connect(public_key, secret_key, base_url))


def _ignore(**_: object) -> None:
    pass
