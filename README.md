# Sales Agent 🇵🇾

A sales agent for a fictional Paraguayan distributor. Shops order by chat, in the Spanish they would use with their seller.
The agent prepares a priced order slip, and the order exists only when a person presses **Confirm**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="site/public/capturas/pendiente-dark.png">
  <img src="site/public/capturas/pendiente-light.png" alt="The chat with the agent's steps and answer. On the right, the order slip is pending, with its total and the Confirm button">
</picture>

**[Watch the two-minute video](https://fabianskier.github.io/sales-agent/en/)**, [read the documentation](https://fabianskier.github.io/sales-agent/en/)
([also in Spanish](https://fabianskier.github.io/sales-agent/)), or [run it](#try-the-demo) with one command. All the products, shops and people are invented.

## The main idea

**The model proposes, the code decides.** Claude understands the message and asks for actions. Prices, totals, stock,
dates and permissions always come from ordinary, tested code. Confirming an order does not go through the model at all.

```mermaid
flowchart LR
    customer([Customer]) -->|"2 cajas de lavandina"| web[Web chat]
    web -->|message + session user| agent[Agent loop]
    agent <-->|proposes a tool| claude[Claude]
    agent -->|runs it, if allowed| business[Business code]
    web ==>|Confirm button| business
    business --> db[(Postgres)]
```

The folders follow the same split:

```
src/sales_agent/
├── business/      products, stock, drafts, orders and deliveries; works without AI
├── agent/         everything that talks to Claude; it may use business/, never the other way around
├── web/           login, orders and chat over HTTP
├── migrations/    database tables
└── database.py, login.py, seed.py, demo.py
web/               the screens, with React and shadcn/ui
site/              the documentation in English and Spanish, with VitePress
```

A [test](tests/test_architecture.py) fails if `business/` imports the agent or the Anthropic SDK.

## Results

Measured with Claude Haiku 5.5, on conversations whose correct result was written in advance:

| | |
|---|---|
| 10 conversations never used to tune the agent, 3 times each | **26 of 30 (87%)**, below our target of 90% |
| Conversations used to tune it | 39 of 39 |
| Six messages that try to trick it, 5 times each | refused 30 of 30 |
| Average cost of a message | USD 0.00075 |
| Median time to answer a message | 2.9 seconds |

The first row is the one that counts. The four failures had the same cause, which is now fixed, but the number stays: running the same
conversations again would no longer measure new messages. The conversations are saved in [`docs/evals`](docs/evals/README.md),
with the problems found and what was done about each one.

**The protection does not depend on the model refusing.** [These tests](tests/agent/test_attacks.py) use a simulated Claude that
already obeys the attacker, and check that the code still stops it.

## Try the demo

You only need [Docker](https://docs.docker.com/get-started/get-docker/), open and running. On macOS or Linux:

```sh
./demo
```

It builds everything, fills its own database with invented shops and past orders, prints the users and a password, and opens
http://127.0.0.1:8080. Every start is a clean demo. `./demo stop` ends it.

The chat needs an [Anthropic API key](https://platform.claude.com/): copy `.env.example` to `.env` and put it there. Each
message is billed to that key, and the agent pauses at USD 1 per day. The demo forgets that count when it starts again.
Without a key, the chat is paused and you can order from the catalog.

If port 8080 is taken, run `DEMO_PORT=8090 ./demo`. On Windows, run it inside [WSL](https://learn.microsoft.com/windows/wsl/install);
we have only tried it on macOS.

## Documentation

**<https://fabianskier.github.io/sales-agent/en/>**, in English and Spanish: a two-minute video, a guided tour with four users, how it works,
security, results and decisions. To work on it, with [Node](https://nodejs.org/):

```sh
cd site && npm install && npm run dev   # http://localhost:5174
```

The business rules are in [`docs/product.md`](docs/product.md), the design rules in [`docs/design.md`](docs/design.md), and the plan
and its history in [`PROGRESS.md`](PROGRESS.md), in Spanish.

## Develop

You need [Docker](https://docs.docker.com/get-started/get-docker/) and [uv](https://docs.astral.sh/uv/getting-started/installation/).
uv installs the right Python version. The screens also need [Node](https://nodejs.org/).

```sh
docker compose up -d --wait   # Postgres, on port 5433
uv run setup-db               # tables and example data
uv run pytest                 # tests, in a separate database
```

Choose a password for an example user, and start the server and the screens in two terminals:

```sh
uv run set-password lucia
uv run --env-file .env web
```

```sh
cd web && npm install && npm run dev   # http://localhost:5173
```

To stop the database, run `docker compose down`. Adding `-v` also deletes its data.

## Technical choices

- **No agent framework.** The [loop](src/sales_agent/agent/loop.py) between Claude and the tools is written here. It is short, and it
  shows what is sent, what runs and when it stops.
- **Python** with strict type checking (mypy), Ruff and pytest.
- **Postgres with plain SQL**, no ORM. There are few tables, and the locking stays visible.
- **React with shadcn/ui** for the screens, and FastAPI for the server.
- **[Langfuse](https://langfuse.com)**, optional and self-hosted, to look at each step of a conversation. Spending limits do not depend on it.

## Known limits

- There are no real customers. Whether shops prefer a chat to a catalog is a hypothesis.
- The test conversations are few, and we wrote them. The agent that answers the distributor's questions about sales has none yet.
- It is made to run on your computer. Before publishing it, see "What is missing" in [`site/en/seguridad.md`](site/en/seguridad.md).
- No credit sales, cancellations, returns or discounts.
- Holidays are loaded up to December 2027. A decree can still move some of the 2027 dates.

## License

[MIT](LICENSE)
