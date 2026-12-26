# sales-agent

A sales agent for a fictional Paraguayan distributor. Shops order in plain Spanish, the agent prepares a priced draft, and
the order is created only when a person presses Confirm.

All products, shops and prices are invented. The plan and the decisions are in [`PROGRESS.md`](PROGRESS.md) (in Spanish).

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
site/              the documentation in Spanish, with VitePress
```

A [test](tests/test_architecture.py) fails if `business/` imports the agent or the Anthropic SDK.

The business rules are in [`docs/product.md`](docs/product.md).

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

The documentation, with a guided tour of the demo, is another site:

```sh
cd site && npm install && npm run dev   # http://localhost:5174
```

To stop the database, run `docker compose down`. Adding `-v` also deletes its data.

## Technical choices

- **Python** with strict type checking (mypy), Ruff and pytest.
- **Postgres with plain SQL**, no ORM. There are few tables, and the locking stays visible.
- **No agent framework.** The loop between Claude and the tools is written here, because understanding it is part of
  the goal.
- **Money is integer guaraníes.** Floats are never used for prices.

## Known limits

- There are no real customers. Whether shops prefer a chat to a catalog is a hypothesis.
- No credit sales, cancellations, returns or discounts.
- Holidays are loaded up to December 2027. A decree can still move some of the 2027 dates.
