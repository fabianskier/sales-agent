"""The agent loop: call Claude, run the tools it asks for, send back the results, and repeat until it answers."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from anthropic import Anthropic
from anthropic.types import MessageParam, ToolResultBlockParam
from psycopg import Connection

from sales_agent.agent.call_log import recorded_call
from sales_agent.agent.daily_limit import can_call
from sales_agent.agent.prompt import instructions, with_draft
from sales_agent.agent.tools import ToolResult, run_tool, tools_for
from sales_agent.agent.tracing import NO_TRACING, Tracing
from sales_agent.business.drafts import get_draft
from sales_agent.business.users import User

# Together these limit what one customer message can cost.
MAX_CALLS = 5
MAX_OUTPUT_TOKENS = 2_000
MAX_MESSAGE_LENGTH = 1_000  # characters

FALLBACK = "Perdón, no pude terminar de responder. Probá de nuevo con otras palabras."
TOO_LONG = "Tu mensaje es muy largo. Acortalo a 1.000 letras o menos y mandalo de nuevo."
PAUSED = "Por hoy el asistente está en pausa. Tu nota de pedido sigue guardada y la podés confirmar igual."
PAUSED_WITHOUT_DRAFT = "Por hoy el asistente está en pausa."


@dataclass(frozen=True)
class Reply:
    text: str
    messages: list[MessageParam]  # the whole conversation, to send again with the next customer message
    stop: str  # "end_turn" if Claude finished; otherwise why it did not
    calls: int
    cost: Decimal


def answer(
    client: Anthropic,
    conn: Connection,
    user: User,
    model: str,
    history: Sequence[MessageParam],
    text: str,
    on_tool: Callable[[str, Mapping[str, object], ToolResult], None] | None = None,
    tracing: Tracing = NO_TRACING,
) -> Reply:
    """Answer one customer message. Each call to Claude is billed, and there are at most MAX_CALLS.

    A message that is too long is not sent to Claude and does not stay in the conversation.

    user is who logged in, and the tools act for them. on_tool is called after each tool runs, to show the steps.
    """
    if len(text) > MAX_MESSAGE_LENGTH:
        return Reply(TOO_LONG, list(history), "message_too_long", calls=0, cost=Decimal(0))

    with tracing.message(user, text) as note:
        reply = _converse(client, conn, user, model, history, text, on_tool, tracing)
        note(output=reply.text, metadata={"stop": reply.stop, "calls": reply.calls})
        return reply


def _converse(
    client: Anthropic,
    conn: Connection,
    user: User,
    model: str,
    history: Sequence[MessageParam],
    text: str,
    on_tool: Callable[[str, Mapping[str, object], ToolResult], None] | None,
    tracing: Tracing,
) -> Reply:
    # Only shops have a draft.
    message: MessageParam = (
        with_draft(text, get_draft(conn, user)) if user.can_order else {"role": "user", "content": text}
    )
    start: list[MessageParam] = [*history, message]
    messages = list(start)
    cost = Decimal(0)
    text_if_unfinished, stop = FALLBACK, "too_many_calls"
    calls = 0

    while calls < MAX_CALLS:
        if not can_call(conn, model, MAX_OUTPUT_TOKENS):
            text_if_unfinished, stop = PAUSED if user.can_order else PAUSED_WITHOUT_DRAFT, "daily_limit"
            break
        with tracing.claude_call(model, instructions(user), messages) as note:
            response, spent = recorded_call(
                conn,
                user,
                model,
                lambda: client.messages.create(
                    model=model,
                    max_tokens=MAX_OUTPUT_TOKENS,
                    system=instructions(user),
                    tools=tools_for(user),
                    messages=messages,
                    output_config={"effort": "low"},
                ),
            )
            note(
                output=response.content,
                usage_details={"input": response.usage.input_tokens, "output": response.usage.output_tokens},
                cost_details={"total": float(spent)},
            )
        calls += 1
        cost += spent
        # The whole response goes back, not only its text: Claude needs its own tool requests and reasoning.
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            visible = "".join(block.text for block in response.content if block.type == "text").strip()
            if visible:
                return Reply(visible, messages, "end_turn", calls, cost)
            stop = "empty_answer"
            break
        if response.stop_reason != "tool_use":
            stop = response.stop_reason or "unknown"
            break
        if calls == MAX_CALLS:
            break  # nobody would read the results

        # Every request needs its result, and they all go together in one message.
        results: list[ToolResultBlockParam] = []
        for block in response.content:
            if block.type == "tool_use":
                with tracing.tool(block.name, block.input) as note:
                    result = run_tool(conn, user, block.name, block.input)
                    note(output=result.content, level="WARNING" if result.is_error else "DEFAULT")
                if on_tool is not None:
                    on_tool(block.name, block.input, result)
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result.content,
                        "is_error": result.is_error,
                    }
                )
        messages.append({"role": "user", "content": results})

    # Drop the unfinished work, so that the next customer message starts from a valid conversation.
    unfinished: MessageParam = {"role": "assistant", "content": text_if_unfinished}
    return Reply(text_if_unfinished, [*start, unfinished], stop, calls, cost)
