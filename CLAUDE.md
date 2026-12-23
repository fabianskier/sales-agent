# sales-agent

A web sales agent for a fictional Paraguayan distributor. Customers order in plain Spanish, the agent prepares a priced
draft, and the order is created only when a person presses Confirm. It must be robust enough to publish as a portfolio
demo, and the user must be able to defend every decision in an interview.

The plan and the current step are in `PROGRESS.md`. Read it first and update it when a step ends.

## How we work
- Talk to the user in Spanish, in plain words. Explain a new term with an example the first time it appears.
- One small step at a time. Finish it, show it working, and wait for the user before the next one.
- Claude writes the code and the user verifies each step. Do not set exercises. Explain the key parts (tools, agent loop,
  confirmation and evals) well enough to defend in an interview, and say how to check them.
- The user knows backend, SQL, Docker and web. They have never used the Anthropic API.
- If something is insecure or too complex, say so and propose something simpler.

## Rules
- The business works without AI: products, stock and orders are plain, tested code.
- The model proposes, code decides. Prices, totals, stock and dates come from code. Money is integer guaraníes.
- Identity comes from the session, never from the chat or from tool arguments.
- An order needs an explicit button press. Code re-checks price and stock, then creates it once.
- The agent loop is ours: no agent frameworks or automatic tool runners. Ordinary libraries are fine.
- Synthetic data only. No secrets in the repo, logs or chat.
- Check current official docs before using a library, API, model or price.
- Never say something works without running it.
- Ask before spending money, creating accounts, publishing or deploying.
- Code, commits and technical docs in English. `PROGRESS.md` in Spanish.
- Use Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`). Never add Anthropic or Claude as co-author, or any
  other AI attribution, to commits or pull requests.
