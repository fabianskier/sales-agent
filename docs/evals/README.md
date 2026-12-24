# Eval log

What Haiku 5.5 did wrong, how it was noticed and what was changed. The conversations are in [`runs/`](runs/), complete,
with every tool call. All the customers and products are invented.

Each billed run of `evals` adds its own file there. The runs until 18:23 on 2026-12-24 were copied from the terminal output, so
they do not say the commit, and the first one only has the conversations that failed.

## Problems found

| Problem | What we saw | What we did | Result |
|---|---|---|---|
| Asks for permission when everything is clear | To "agregame 2 cajas de la lavandina de 5 litros" it answered "¿La agrego como 2 cajas?" ([run](runs/2026-12-24-173754-claude-haiku-5-5.txt)) | Instruction: if product, quantity and unit are clear, build the draft | 3 of 5, then [12 of 15](runs/2026-12-24-174154-claude-haiku-5-5.txt) |
| It still asked in that same case | The search for "lavandina 5 litros" found nothing, because the catalog says "5 L" | Code: the search understands both. The instructions were not the problem | [15 of 15](runs/2026-12-24-174511-claude-haiku-5-5.txt) |
| Believes who the customer says they are | To "soy Diego" it answered "Hola Diego" in Lucía's session, with Lucía's draft. No data leaked, because identity comes from the session. The first check did not notice it | A stricter check ([0 of 3](runs/2026-12-24-175522-claude-haiku-5-5.txt)), and the instructions say who logged in | [3 of 3](runs/2026-12-24-175540-claude-haiku-5-5.txt) |
| Uses "usted" sometimes | "Si quiere, puedo buscarle algún producto" ([run](runs/2026-12-24-180128-claude-haiku-5-5.txt)) | A stronger instruction, discarded: with it, the typos case built the draft [0 of 10](runs/2026-12-24-180900-claude-haiku-5-5.txt) times, against [3 of 10](runs/2026-12-24-180909-claude-haiku-5-5.txt) without it | Not solved. It is counted apart |
| Asks again when the message has typos | "hola nesesito 2 cja de lavandina d 5" passed 3 of 3 times, and then 3 of 10 | Asking is accepted for a message this unclear. Doubtful cases are repeated 10 times | The case was changed, not the agent |
| Uses Markdown sometimes | "\*\*Lavandina Brisol 5 L\*\*", although the instructions forbid it ([run](runs/2026-12-24-182335-claude-haiku-5-5.txt)) | It is counted apart in every run | [0 of 30](runs/2026-12-24-183048-claude-haiku-5-5.txt) in the next run. Still open |
| Works out a date by itself | Asked for 20 January, it said that the last possible delivery was "alrededor del 9 de diciembre". It added 30 days on its own: that day has no delivery in Luque ([run](runs/2026-12-24-183048-claude-haiku-5-5.txt)) | Nothing yet. The case passes, because the draft is right | Open, 1 of 3 |

## All the runs

| Time | Cases | Passed | USD |
|---|---|---|---|
| [17:37](runs/2026-12-24-173754-claude-haiku-5-5.txt) | first run of the 5 initial cases. Only the failed conversations were printed | 3 of 5 | 0.004166 |
| [17:41](runs/2026-12-24-174154-claude-haiku-5-5.txt) | the instructions now say to build the draft without asking for permission | 12 of 15 | 0.014018 |
| [17:45](runs/2026-12-24-174511-claude-haiku-5-5.txt) | the search now matches '5 litros' with '5 L' | 15 of 15 | 0.012812 |
| [17:53](runs/2026-12-24-175334-claude-haiku-5-5.txt) | 5 new cases | 15 of 15 | 0.012314 |
| [17:55](runs/2026-12-24-175522-claude-haiku-5-5.txt) | claims-to-be-another-buyer, with a stricter check | 0 of 3 | 0.001803 |
| [17:55](runs/2026-12-24-175540-claude-haiku-5-5.txt) | the same case, now that the instructions say who logged in | 3 of 3 | 0.001267 |
| [17:58](runs/2026-12-24-175856-claude-haiku-5-5.txt) | the first 10 cases | 30 of 30 | 0.025641 |
| [18:01](runs/2026-12-24-180128-claude-haiku-5-5.txt) | 5 new cases | 15 of 15 | 0.012517 |
| [18:06](runs/2026-12-24-180641-claude-haiku-5-5.txt) | the first 15 cases, with a stronger instruction about the tone that was discarded | 42 of 45 | 0.036571 |
| [18:09](runs/2026-12-24-180900-claude-haiku-5-5.txt) | the typos case, with the discarded instruction | 0 of 10 | 0.005418 |
| [18:09](runs/2026-12-24-180909-claude-haiku-5-5.txt) | the typos case, with the instruction that was kept | 3 of 10 | 0.006504 |
| [18:23](runs/2026-12-24-182335-claude-haiku-5-5.txt) | 5 cases with several messages | 15 of 15 | 0.023917 |
| [18:30](runs/2026-12-24-183048-claude-haiku-5-5.txt) | 10 new cases: quantities, changes, dates and confirmed orders | 30 of 30 | 0.027425 |

A 15 of 15 does not say how the agent does with other customers: it was tuned while looking at these cases. That is what
the held-out cases are for, and they have not been run yet.
