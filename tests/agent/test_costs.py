from decimal import Decimal

import pytest

from sales_agent.agent.costs import MAX_PROMPT_TOKENS, call_cost


@pytest.mark.parametrize(
    ("model", "expected"),
    [("claude-opus-5-6", "0.014"), ("claude-sonnet-5-6", "0.007"), ("claude-haiku-5-5", "0.00035")],
)
def test_cost_adds_input_and_output(model: str, expected: str) -> None:
    assert call_cost(model, input_tokens=1_000, output_tokens=500) == Decimal(expected)


def test_unknown_model_has_no_cost() -> None:
    with pytest.raises(KeyError):
        call_cost("unknown", 1, 1)


@pytest.mark.parametrize(("input_tokens", "output_tokens"), [(-1, 0), (0, -1), (MAX_PROMPT_TOKENS + 1, 0)])
def test_invalid_tokens_are_rejected(input_tokens: int, output_tokens: int) -> None:
    with pytest.raises(ValueError):
        call_cost("claude-haiku-5-5", input_tokens, output_tokens)
