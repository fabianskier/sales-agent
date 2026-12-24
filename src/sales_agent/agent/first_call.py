"""Send one message to Claude and show what it costs. There are no tools and no agent yet."""

import argparse
import os
import sys

import anthropic
from anthropic import Anthropic
from anthropic.types import Message, MessageParam

from sales_agent.agent.costs import PRICES, call_cost

# Limits what one call can cost. The model's private reasoning also counts as output.
MAX_OUTPUT_TOKENS = 2_000

SYSTEM = (
    "Sos el asistente de ventas de una distribuidora paraguaya. Respondé en español paraguayo, con voseo y en pocas "
    "frases. Todavía no tenés acceso al catálogo, al stock ni a las fechas de entrega: no inventes productos, precios "
    "ni fechas, y decí que no podés verlos."
)
DEFAULT_TEXT = "Hola, necesito 2 cajas de lavandina para el viernes. ¿Cuánto sale?"


def count_input_tokens(client: Anthropic, model: str, text: str) -> int:
    """Ask the API how many tokens the message has. This request is free."""
    messages: list[MessageParam] = [{"role": "user", "content": text}]
    return client.messages.count_tokens(model=model, system=SYSTEM, messages=messages).input_tokens


def send(client: Anthropic, model: str, text: str) -> Message:
    """Send the message. This request is billed."""
    messages: list[MessageParam] = [{"role": "user", "content": text}]
    return client.messages.create(
        model=model,
        max_tokens=MAX_OUTPUT_TOKENS,
        system=SYSTEM,
        messages=messages,
        output_config={"effort": "low"},
    )


def reply_text(message: Message) -> str:
    """Return the visible text. A response can also contain other blocks, such as reasoning."""
    return "".join(block.text for block in message.content if block.type == "text")


def run(client: Anthropic, model: str, text: str) -> None:
    input_tokens = count_input_tokens(client, model, text)
    print(f"Model: {model}")
    print(f"Message: {text}")
    print(f"Input tokens (estimate): {input_tokens}")
    print(f"Maximum cost (estimate): USD {call_cost(model, input_tokens, MAX_OUTPUT_TOKENS):.6f}")
    if input("Send it? [y/N] ").strip().lower() != "y":
        print("Not sent. Nothing was spent.")
        return

    message = send(client, model, text)
    usage = message.usage
    print(f"\n{reply_text(message)}\n")
    print(f"Stop reason: {message.stop_reason}")
    print(f"Tokens: {usage.input_tokens} input, {usage.output_tokens} output")
    print(f"Real cost: USD {call_cost(model, usage.input_tokens, usage.output_tokens):.6f}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text", nargs="?", default=DEFAULT_TEXT)
    parser.add_argument("--model", choices=list(PRICES), required=True)
    args = parser.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY is missing. Put it in .env and run: uv run --env-file .env first-call --model ...")

    # No automatic retries, so one confirmation is one billed request.
    with Anthropic(max_retries=0, timeout=60.0) as client:
        try:
            run(client, args.model, args.text)
        except anthropic.AuthenticationError:
            sys.exit("The API rejected the key. Check ANTHROPIC_API_KEY in .env.")
        except anthropic.APIStatusError as error:
            sys.exit(f"The API returned an error ({error.status_code}): {error.message}")
        except anthropic.APIConnectionError:
            sys.exit("Could not reach the API, or it took too long.")
