from dataclasses import dataclass
from decimal import Decimal

# Above this prompt size some models charge more, so our prices would be wrong.
MAX_PROMPT_TOKENS = 100_000


@dataclass(frozen=True)
class ModelPrice:
    """US dollars per million tokens."""

    input: Decimal
    output: Decimal


# Checked on 2026-12-24: https://platform.claude.com/docs/en/about-claude/pricing
PRICES = {
    "claude-opus-5-6": ModelPrice(input=Decimal(4), output=Decimal(20)),
    "claude-sonnet-5-6": ModelPrice(input=Decimal(2), output=Decimal(10)),
    "claude-haiku-5-5": ModelPrice(input=Decimal("0.10"), output=Decimal("0.50")),
}


def call_cost(model: str, input_tokens: int, output_tokens: int) -> Decimal:
    """Return the cost in US dollars of one call that does not use the prompt cache."""
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("tokens cannot be negative")
    if input_tokens > MAX_PROMPT_TOKENS:
        raise ValueError(f"the prompt cannot exceed {MAX_PROMPT_TOKENS} tokens")
    price = PRICES[model]
    return (input_tokens * price.input + output_tokens * price.output) / 1_000_000
