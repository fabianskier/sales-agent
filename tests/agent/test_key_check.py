import httpx2
import pytest
from anthropic import Anthropic, DefaultHttpxClient

from sales_agent.agent import key_check


def client_that_gets(status: int) -> Anthropic:
    def reply(request: httpx2.Request) -> httpx2.Response:
        assert (request.method, request.url.path) == ("GET", "/v1/models/claude-haiku-5-5")  # Never a billed message.
        if status == 0:
            raise httpx2.ConnectError("no network")
        return httpx2.Response(status, json={"id": "claude-haiku-5-5", "type": "model"})

    http_client = DefaultHttpxClient(transport=httpx2.MockTransport(reply))
    return Anthropic(api_key="test", max_retries=0, http_client=http_client)


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (200, "prendido"),
        (401, "rechazó la clave"),
        (403, "rechazó la clave"),
        (529, "error 529"),
        (0, "no hay conexión"),
    ],
)
def test_says_if_the_chat_will_work(status: int, expected: str) -> None:
    assert expected in key_check.check_key(client_that_gets(status))


def test_without_a_key_it_asks_nobody(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    key_check.main()

    assert "falta ANTHROPIC_API_KEY" in capsys.readouterr().out
