# sales-agent

A sales agent for a fictional Paraguayan distributor. Shops order in plain Spanish, the agent prepares a priced draft, and
the order is created only when a person presses Confirm.

The ordering system works. The agent and the web chat are not built yet: see [`PROGRESS.md`](PROGRESS.md) (in Spanish).
All products, shops and prices are invented.

## The main idea

**The model proposes, the code decides.** Claude will understand the message and ask for actions. Prices, totals, stock,
dates and permissions always come from ordinary, tested code. Confirming an order does not go through the model at all.

```mermaid
flowchart LR
    customer([Customer]) -->|"2 cajas de lavandina"| web[Web chat]
    web -->|message + session user| agent[Agent loop]
    agent <-->|proposes a tool| claude[Claude]
    agent -->|runs it, if allowed| business[Business code]
    web ==>|Confirm button| business
    business --> db[(Postgres)]

    classDef planned stroke-dasharray: 5 5
    class web,agent,claude planned
```

Dashed boxes are not built yet.

The folders follow the same split:

```
src/sales_agent/
├── business/      products, stock, drafts, orders and deliveries; works without AI
├── agent/         everything that talks to Claude; it may use business/, never the other way around
├── migrations/    database tables
└── database.py, seed.py, setup_db.py
```

A [test](tests/test_architecture.py) fails if `business/` imports the agent or the Anthropic SDK.

The business rules are in [`docs/product.md`](docs/product.md).

## Run it

You need [Docker](https://docs.docker.com/get-started/get-docker/) and [uv](https://docs.astral.sh/uv/getting-started/installation/).
uv installs the right Python version. No API key is needed yet.

```sh
docker compose up -d --wait   # Postgres, on port 5433
uv run setup-db               # tables and example data
uv run pytest                 # tests, in a separate database
```

There is no screen yet. This places an order from the terminal and then undoes it:

```sh
uv run python - <<'PY'
import psycopg

from sales_agent.database import database_url
from sales_agent.business.drafts import set_draft_line
from sales_agent.business.orders import confirm_draft
from sales_agent.business.quantities import boxes_to_units
from sales_agent.business.users import get_user

with psycopg.connect(database_url()) as conn:
    lucia = get_user(conn, "lucia")
    draft = set_draft_line(conn, lucia, "LIM-001", boxes_to_units(2, 12))
    print("Draft total:", draft.total)

    first = confirm_draft(conn, lucia, draft.version)
    second = confirm_draft(conn, lucia, draft.version)
    print("Order lines:", first.order.lines)
    print("Pressing twice gives the same order:", first == second)

    conn.rollback()
PY
```

To stop the database, run `docker compose down`. Adding `-v` also deletes its data.

## Technical choices

- **Python** with strict type checking (mypy), Ruff and pytest.
- **Postgres with plain SQL**, no ORM. There are few tables, and the locking stays visible.
- **No agent framework.** The loop between Claude and the tools will be written here, because understanding it is part of
  the goal.
- **Money is integer guaraníes.** Floats are never used for prices.

## Known limits

- There are no real customers. Whether shops prefer a chat to a catalog is a hypothesis.
- No credit sales, cancellations, returns or discounts.
- Holidays are loaded up to December 2027. A decree can still move some of the 2027 dates.
