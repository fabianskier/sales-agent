# Results

We measure the agent with **evals**: test chats whose correct result was written in advance. For example, after “Add 2 boxes of the
5-liter bleach”, the slip has to end with 8 units of that product. A program checks the slip and the answer, and counts the passes.

All the numbers are from Claude Haiku 5.5.

## How often it gets it right

| Test | Passed | What it tells |
|---|---|---|
| **Held-out cases** | **26 of 30 (87%)** | How it does with messages that we did not use to tune it |
| Tuning cases | 39 of 39 | That a change did not break what already worked |
| Attacks | 30 of 30 | How it answers [six messages that try to trick it](/en/seguridad) |

**The honest number is 87%.** We used the tuning cases to correct the agent, so it is expected that they all pass. The held-out ones are
10 chats that we did not look at until the end, repeated 3 times.

Our goal was 90%, and we did not reach it. The four failures had the same cause: the agent forgot that there was already a slip. We fixed
it and added new cases that do pass, but we did not change the 87%: repeating the same cases after fixing them would no longer measure new
messages.

## What it costs and how long it takes

| Measure | Value |
|---|---|
| Average cost per message | USD 0.00075 |
| A thousand messages | about USD 0.75 |
| Typical response time | 2.9 seconds |
| 95% answer in less than | 5.2 seconds |
| All the eval runs together | USD 0.34 |

The cost comes from the 46 messages of the last full run, and the times from 374 chats with a single message.

## Inside a message, with Langfuse

[Langfuse](https://langfuse.com) is an open source tool that records each step of the agent. It is installed on a computer of our own, so
the chats do not go to one more service: only to Anthropic, which needs them to answer.

This is what it recorded when Benjamín asked for 3 boxes of 5-liter bleach and one box of warm-light bulbs in the
[guided tour](/en/recorrido):

<Captura single name="langfuse" :width="2494" :height="844" alt="Langfuse: on the left, the steps of the message with their time and cost; on the right, Benjamín's message and the agent's answer" />

The same steps, drawn by when each one started and how long it took:

<Traza />

In total, 3.9 seconds and USD 0.0012. Two things stand out:

- **Almost all the time is Claude's.** Our code, database included, used about 20 thousandths of a second. To answer faster, we would have
  to call Claude fewer times, not speed up the database.
- **Claude asked for two tools together.** It searched for both products in a single call, and that saved a round.

**It also showed us a problem that the evals did not see.** In one chat, Claude gave the price of a box, but the tool had only given it the
price of a unit: it had done the multiplication on its own. The number was right, but nothing guaranteed it. Now the code gives it both
prices.

Langfuse is optional and only for looking. The spending limit uses our own table, so that it keeps working even if Langfuse is off.

## What problems we found

| Problem | Cause | Solution | Solved? |
|---|---|---|---|
| It asked for permission even when everything was clear | The search did not find “5 litros”, because the catalog says “5 L” | Code: it understands both | Yes |
| To “I'm Diego” it answered “Hi Diego” in Lucía's session | It did not know who had logged in | The instructions tell it | Yes |
| It forgot the slip that was already there | It did not always look it up | Code: the slip goes with every message | Yes |
| It made up the last possible delivery date | It added 30 days on its own | Code: the tool gives it the date | Yes |
| It mentions a channel for entering discounts | That channel does not exist | None yet | No |
| It sometimes writes confusing sentences or uses Markdown | It happens even though the instructions forbid it | Markdown is counted in every run | No |

**What we learned:** giving the model the right data almost always worked better than adding another instruction. Once we tried a stronger
instruction about tone, and it made another case worse.

## What these numbers do not say

- They are few cases, and we wrote them. There were no real customers.
- The program looks for words and checks the slip. It does not notice a confusing sentence if the data is right.
- Oscar's agent, which answers questions about sales, has no evals yet. We have only tried it by hand.

## Repeat it

You need the development database and a key. A full run costs about USD 0.03:

```sh
uv run --env-file .env evals
```

Each run saves its full chats in `docs/evals/runs/`. The log of problems and runs is in `docs/evals/README.md`.
