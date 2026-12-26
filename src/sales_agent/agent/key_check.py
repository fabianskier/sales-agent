"""Tell in one line whether the chat of the demo will work. ./demo shows it when it starts.

It asks the API for the model's description, which generates no text and uses no tokens.
"""

import os

import anthropic
from anthropic import Anthropic

from sales_agent.agent.chat import DEFAULT_MODEL

CATALOG = "Se puede pedir desde el catálogo."


def check_key(client: Anthropic) -> str:
    try:
        client.models.retrieve(DEFAULT_MODEL)
    except anthropic.AuthenticationError, anthropic.PermissionDeniedError:
        return "NO va a responder: Anthropic rechazó la clave. Corregila en .env y volvé a correr ./demo"
    except anthropic.APIConnectionError:
        return "no se pudo revisar la clave, porque no hay conexión con Anthropic. Sin conexión no responde."
    except anthropic.APIStatusError as error:
        return f"no se pudo revisar la clave: Anthropic devolvió el error {error.status_code}. Puede fallar."
    return "prendido, con tu clave de Anthropic. Cada mensaje se cobra: el tope es USD 1 por día."


def main() -> None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(f"en pausa, porque falta ANTHROPIC_API_KEY en .env. {CATALOG}")
        return
    with Anthropic(max_retries=1, timeout=10.0) as client:
        print(check_key(client))


if __name__ == "__main__":
    main()
