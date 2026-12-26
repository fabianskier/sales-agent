# Decisions

What we chose, what we left out and what would change our mind. None of these is the only possible answer: they are the ones that suit a
small demo that has to be explainable from end to end.

## About the agent

### The model proposes and the code decides

- **Alternative:** give Claude a tool to confirm orders, and ask it in the instructions to use it carefully.
- **Why not:** an instruction can be ignored or worked around. A tool that does not exist cannot.
- **What it costs:** the person has to press a button. They cannot close an order just by writing.

### The loop written by hand

- **Alternative:** an agent framework, which comes with the loop already made.
- **Why not:** it is a few lines, and understanding them was part of the goal. It shows what is sent, what runs and where it stops.
- **When it would change:** if we needed several coordinated agents, or tasks that last hours.

### Claude Haiku 5.5

| Model | Cost of the same message |
|---|---|
| Haiku 5.5 | USD 0.00008 |
| Sonnet 5.6 | USD 0.00244 |
| Opus 5.6 | USD 0.00386 |

- **Why Haiku:** in that first test it cost about 30 times less than Sonnet, and later it passed all the tuning cases.
- **We also tried a local model**, `qwen3:14b`. It used the tools well, but took between 10 and 49 seconds per call.
- **What we don't know:** whether Sonnet would do better on the [held-out cases](/en/resultados). We did not run them with it.
- **When it would change:** if the errors cost more than the difference in price.

### Evals checked with code

- **Alternative:** use another model to judge the answers.
- **Why not:** checking the slip with code is free and always gives the same result.
- **What it costs:** it does not notice a confusing sentence if the data is right. We found those by reading the chats.

### No MCP

- **What it is:** a standard that lets different applications share tools with a model.
- **Why not:** here a single program uses the tools, so it would be one more piece with no benefit.
- **When it would change:** if another application needed the same tools.

## About the business

### It works without AI

- **Alternative:** have everything go through the chat.
- **Why not:** if Anthropic is down or the spending limit is reached, the shop still has to be able to order.
- **How it is kept:** the business code cannot use anything from the agent. A test fails if someone mixes them.

### Plain SQL, no ORM

An **ORM** is a library that writes the database queries for you.

- **Why not:** there are few tables, and the most delicate part is locking the stock when two people confirm at once. With SQL, that stays
  visible.
- **When it would change:** with many more tables, where writing every query by hand would be repetitive.

### The price you saw is the price you confirm

- **Alternative:** charge the new price if it changed while the person was deciding.
- **Why not:** nobody should confirm one total and pay another. If it changed, even if it went down, the updated slip is shown and the
  person confirms again.

### Sessions in the database, not JWT

A **JWT** is a credential that validates itself, without asking the database.

- **Why not:** that is exactly why it is hard to cancel before it expires. With the session stored, **Salir** (log out) ends it immediately.
- **What it costs:** one database query per request. At this size, it is not noticeable.

## About the demo

### The chat is not published on the internet

- **Why not:** we would have to pay for a server and for strangers' messages, and solve the [remaining risks](/en/seguridad#what-is-missing).
- **What it costs:** there is no link to try it with one click. A single command to run it, the video and this documentation make up for it.

### Langfuse on a computer of our own

- **Alternatives:** Laminar and Phoenix, which do something similar.
- **Why Langfuse:** it was the most used of the three, and it can be installed at no cost.
- **The limit we set:** it is only for looking. If it is off, the agent and the spending limit work the same.

### What we left out

Credit, cancellations, returns, negotiated discounts, WhatsApp and screens to manage products. They add work without showing anything new
about the agent, and we preferred a single complete function: selling.

## What we would do differently

- **Save every eval run from the beginning.** The first ones were copied from the terminal, and the first one has chats missing.
- **Make the simulated Claude stricter from the start.** One change broke all the chats with several messages and the tests passed anyway,
  because the simulated one did not check the same things as the real API.
- **Talk to real shops earlier.** That they prefer a chat to a catalog is still an assumption.
