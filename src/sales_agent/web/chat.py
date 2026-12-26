"""The chat: each message goes to the agent, and the screen gets the answer, its steps and the draft."""

import hashlib
import json
import logging
import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from functools import cache
from typing import Annotated
from uuid import UUID

import anthropic
from anthropic import Anthropic
from fastapi import APIRouter, Depends, FastAPI, HTTPException, status
from psycopg import Connection
from pydantic import StringConstraints

from sales_agent.agent.chat import DEFAULT_MODEL, MAX_SESSION_COST
from sales_agent.agent.daily_limit import can_call
from sales_agent.agent.loop import MAX_MESSAGE_LENGTH, MAX_OUTPUT_TOKENS, answer
from sales_agent.agent.prompt import instructions
from sales_agent.agent.tools import ToolResult, tools_for
from sales_agent.agent.tracing import NO_TRACING, Tracing, tracing_from_env
from sales_agent.business.drafts import get_draft
from sales_agent.business.users import User
from sales_agent.web import conversations
from sales_agent.web.conversations import Entry, Step, Summary
from sales_agent.web.session import CurrentUser, connect
from sales_agent.web.views import DraftView, draft_view

log = logging.getLogger("uvicorn.error")


@dataclass(frozen=True)
class Assistant:
    """The connection to Claude. Without an API key there is none, and only the catalog works."""

    client: Anthropic | None
    tracing: Tracing = NO_TRACING


@dataclass(frozen=True)
class Message:
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_MESSAGE_LENGTH)]


@dataclass(frozen=True)
class Chat:
    entries: list[Entry]
    draft: DraftView | None  # Only for shops.
    is_paused: bool  # The assistant cannot answer anybody now: order from the catalog.
    is_full: bool  # This conversation spent its share: start another one.
    previous: list[Summary]


@cache
def get_assistant() -> Assistant:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return Assistant(None)
    # The library does not retry on its own, so the calls we count are the calls we pay for.
    return Assistant(Anthropic(max_retries=0, timeout=60.0), tracing_from_env())


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    if get_assistant.cache_info().currsize:
        get_assistant().tracing.close()


type CurrentAssistant = Annotated[Assistant, Depends(get_assistant)]

router = APIRouter(prefix="/api/chat")


@router.get("")
def read(user: CurrentUser, assistant: CurrentAssistant) -> Chat:
    with connect() as conn:
        return _chat(conn, user, assistant)


@router.get("/{conversation_id}")
def read_one(conversation_id: UUID, user: CurrentUser) -> list[Entry]:
    """Show a previous conversation. It is only to read: Claude does not continue it."""
    with connect() as conn:
        entries = conversations.get_entries(conn, user, conversation_id)
    if entries is None:
        # The same answer when it belongs to someone else, so nobody learns that it exists.
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no such conversation")
    return entries


@router.post("")
def send(message: Message, user: CurrentUser, assistant: CurrentAssistant) -> Chat:
    """Answer one message. Each call to Claude is billed."""
    if not user.can_chat:
        raise PermissionError("admins do not use the agent")
    if assistant.client is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "the assistant is off")

    with connect(autocommit=True) as conn:
        if not conversations.take_turn(conn, user):
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "still answering the previous message")
        conversation = conversations.get_open(conn, user)
        if conversation is None or conversation.setup_hash != _setup_hash(user):
            conversation = conversations.start(conn, user, _setup_hash(user))
        if conversation.cost >= MAX_SESSION_COST:
            return _chat(conn, user, assistant)

        steps: list[Step] = []

        def add_step(name: str, tool_input: Mapping[str, object], result: ToolResult) -> None:
            steps.append(Step(name, dict(tool_input), result.content, result.is_error))

        try:
            reply = answer(
                assistant.client,
                conn,
                user,
                DEFAULT_MODEL,
                conversation.messages,
                message.text,
                on_tool=add_step,
                tracing=assistant.tracing.for_conversation(conversation.id),
            )
        except anthropic.APIError as error:
            # Only the type: the text of the error can repeat what the customer wrote.
            log.error("Claude did not answer: %s", type(error).__name__)
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "the assistant did not answer") from None

        entries = [*conversation.entries, Entry("customer", message.text), Entry("agent", reply.text, steps)]
        conversations.save(conn, conversation, reply.messages, entries, conversation.cost + reply.cost)
        return _chat(conn, user, assistant)


@router.delete("")
def start_again(user: CurrentUser, assistant: CurrentAssistant) -> Chat:
    """Leave this conversation. The draft stays."""
    with connect() as conn:
        conversations.close(conn, user)
        return _chat(conn, user, assistant)


def _chat(conn: Connection, user: User, assistant: Assistant) -> Chat:
    conversation = conversations.get_open(conn, user)
    return Chat(
        entries=[] if conversation is None else conversation.entries,
        draft=draft_view(conn, user, get_draft(conn, user)) if user.can_order else None,
        is_paused=assistant.client is None or not can_call(conn, DEFAULT_MODEL, MAX_OUTPUT_TOKENS),
        is_full=conversation is not None and conversation.cost >= MAX_SESSION_COST,
        previous=conversations.list_finished(conn, user),
    )


def _setup_hash(user: User) -> str:
    """Identify what Claude reads before the conversation. If we change it, the API rejects the old conversations."""
    setup = json.dumps([DEFAULT_MODEL, instructions(user), tools_for(user)])
    return hashlib.sha256(setup.encode()).hexdigest()
