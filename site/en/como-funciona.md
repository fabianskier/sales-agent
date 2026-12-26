# How it works

This page follows a message from the moment Benjamín writes it until there is an order. There are two separate paths, and **Claude only
takes part in the first one**.

<Camino />

Claude can make a mistake when it fills the slip or explains it, but it cannot create an order. The slip always shows the data from the
code, and the person checks it before confirming.

## 1. The message arrives

Benjamín asks for 3 boxes of 5-liter bleach:

> Mandame 3 cajas de lavandina de 5 litros {lang=es}

The server knows who this is from the **session**: at login, the browser received a credential that it sends with every request. What
the message says does not change that. If it says “I'm Diana”, it is still Benjamín.

Along with the message, Claude receives three things:

- **The instructions:** how to talk and what to do when in doubt. For example, to ask if several products match.
- **The tools** it can ask for.
- **The current order slip**, to understand phrases like “take one off”.

## 2. Claude asks for tools

A **tool** is a function of ours that Claude can ask for by name. Claude does not run it or touch the database: it returns a written
request, and our code decides whether to carry it out.

| A buyer can | Tool |
|---|---|
| Search products, prices and stock | `search_products` |
| See their slip | `get_draft` |
| Change a quantity in their slip | `set_draft_line` |
| See the delivery days | `get_delivery_dates` |
| Change the delivery date | `set_delivery_date` |
| See their orders | `list_orders` |

**There is no tool to confirm, and none that takes who the customer is.** What does not exist cannot be asked for, by mistake or by
trickery.

For the bleach, Claude searches for the product and then asks for this:

```json
{ "code": "LIM-002", "quantity": 3, "unit": "box" }
```

It sends no price and no total. Our code checks the data, converts 3 boxes into 12 units, looks at the stock and calculates:

```json
{
  "lines": [
    {
      "code": "LIM-002",
      "name": "Lavandina Brisol 5 L",
      "units": 12,
      "unit_price_gs": 32000,
      "total_gs": 384000
    }
  ],
  "total_gs": 384000,
  "delivery_date": "martes 2026-12-29"
}
```

If the request is for 300 boxes, the slip does not change, and Claude receives an error that it can understand and explain to the person:

```
Not enough stock, so the draft did not change. Available: 40 units,
which is 10 full boxes of 4. Tell the customer and let them decide
```

On the web, you can see these exchanges by opening the steps above each answer.

## 3. The agent loop

Claude does not solve everything in one call: it asks for a tool, reads the result and decides how to go on. Repeating that until it has
an answer is the **agent loop**. In short, it is this:

```python
while calls < MAX_CALLS:                          # 5 at most
    if not can_call(...):                         # daily spending limit
        break
    response = client.messages.create(...)        # this is billed
    calls += 1
    messages.append(response)

    if response.stop_reason == "end_turn":        # Claude finished
        return response.text
    if response.stop_reason != "tool_use":        # it stopped for another reason
        break

    results = [run_tool(user, request) for request in response.tool_requests]
    messages.append(results)                      # Claude reads them next

return "Perdón, no pude terminar de responder."   # "Sorry, I couldn't finish answering."
```

The full code is in `src/sales_agent/agent/loop.py`. Three details matter:

- **`user` comes from the session**, not from what Claude asked for.
- **Claude remembers nothing between calls.** Each time, it is sent the whole chat, with its requests and the results.
- **Everything has a limit**, so that a mistake cannot spend without control:

| Limit | Value |
|---|---|
| Characters per message | 1,000 |
| Calls to Claude per message | 5 |
| Spending per chat | USD 0.05 |
| Spending per day, for everyone together | USD 1 |

The loop is written by hand, without an agent framework. It is a few lines, and it shows what is sent, what runs and when it stops.

## 4. The person confirms

Benjamín sees the slip: 3 boxes, ₲ 384.000, delivery on Tuesday. When the **Confirmar** button is pressed, the browser sends a single
piece of data: **the version number** of the slip on the screen. That number goes up with every change.

From here on, Claude is not involved. `confirm_draft`, in `src/sales_agent/business/orders.py`, does everything inside a
**transaction**: either all of it is saved or none of it is.

| Step | What it prevents |
|---|---|
| 1. Locks the slip | Two clicks being processed at once |
| 2. If that version is already an order, returns that same one | A repeated order |
| 3. Compares the version with the current one | Confirming something different from what is on the screen |
| 4. Checks the delivery date | Promising a day that can no longer be met |
| 5. Locks the products, always in the same order | Two customers blocking each other |
| 6. Compares prices and stock | Charging another price or overselling |
| 7. Takes the stock and creates the order, together | Taking stock without an order |

If something changed, it does not create the order: it shows the updated slip and the person decides again.

The stock is checked and taken in a single database statement. That way, two customers cannot both get the same last box:

<<< ../../src/sales_agent/business/stock.py{16-18}

## If the AI is not available

The catalog, the slip and the confirmation do not depend on Claude. If there is no key, the spending limit is reached or Anthropic does
not answer, the business code carries on. In the first two cases, the web says so and shows the catalog to keep ordering.

The folders have the same separation, and a test fails if someone breaks it:

- `business/`: products, stock, slips, orders and deliveries. It cannot use anything from `agent/`.
- `agent/`: everything that talks to Claude. It uses `business/`.
- `web/`: receives the messages and the clicks, and calls the other two.

## Check it

These tests use a simulated Claude, so they cost nothing. You need the development database, as the README explains:

```sh
uv run pytest tests/agent/test_loop.py        # the loop and its limits
uv run pytest tests/business/test_orders.py   # the confirmation
uv run pytest tests/test_architecture.py      # the separation of the folders
```
