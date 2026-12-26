# Product definition

Agreed on 2026-12-22. Changes to this document are product decisions and are logged in `PROGRESS.md`.

## Goal

A sales agent for a fictional Paraguayan distributor. Shops order in plain Spanish, the agent prepares a priced draft,
and the order exists only after a person presses Confirm.

It is a portfolio project built with production practices and synthetic data. It has no real customers.

## Business

- The distributor sells to shops, not to end consumers.
- About 100 invented products in four categories: cleaning, building supplies, lighting and sweets.
- Brands, codes and prices are invented. No real catalogs, photos, logos or barcodes go in the repository.
- Prices are per unit, in integer guaraníes. There is no box discount.
- Payment is on delivery. Delivery is free.

## Roles

| Role | Can do | Uses the agent |
|---|---|---|
| Buyer | Build and confirm orders; see only their own orders | Yes |
| Shop owner | Everything a buyer can; see all orders of their shop | Yes |
| Distributor owner | See all orders; ask about sales, orders and stock | Yes, only to look |
| Admin | See all orders; read every conversation, with the agent's steps and cost, for diagnosis | No |

- Users log in with a username and password. There is no public sign-up.
- Example data creates two shops, each with an owner and buyers, the owner of the distributor and one
  admin. One command resets it.

## What the agent can do

1. Search products.
2. Check price and stock.
3. Build and edit the draft.
4. Check delivery dates.
5. Show the orders the user is allowed to see.

For anything else, it says it cannot do it and shows a fictional contact.

## Rules

### Products and quantities
- WHEN several products match a request, THEN they are shown and the customer chooses. A usual purchase may be listed
  first and marked, but it is never chosen automatically.
- WHEN a quantity does not say units or boxes and it is unclear, THEN the agent asks.
- WHEN boxes are ordered, THEN code converts them to units. Example: 2 boxes of 12 are 24 units.
- WHEN a fraction is requested, THEN the agent offers the presentations that exist. Quantities are whole numbers.
- WHEN 10 are requested and 6 are available, THEN 6 are offered, the shortage is stated and the customer decides.

### Draft
- Each buyer or owner has one active draft at most. It expires after 24 hours without changes.
- A draft does not reserve stock.
- A draft can also be built by hand from the catalog, without AI.

### Confirmation
- WHEN Confirm is pressed, THEN it applies only to the exact draft version shown.
- WHEN the draft changed elsewhere, THEN the old button is rejected and the current draft is shown.
- WHEN the customer writes "sí, confirmo", THEN no order is created and the agent points to the button.
- WHEN a price changed, up or down, THEN no order is created, the new total is shown and confirmation is asked again.
- WHEN stock is no longer enough, THEN no order is created and the customer decides. Orders are never partial by surprise.
- WHEN Confirm is pressed twice, THEN there is one order and stock is deducted once.
- WHEN two customers want the last units, THEN the first to confirm gets them.
- An order ends as "confirmed". The person who built it confirms it; there is no owner approval.

### Delivery
- Each shop belongs to a zone with fixed delivery days. Example: Luque, Tuesday and Friday.
- The cutoff is 16:00 on the previous day, Paraguay time.
- WHEN there is no delivery on the requested day, or its cutoff has passed, THEN the next delivery day is proposed and
  the customer is told.
- WHEN no date is requested, THEN the draft takes the first possible delivery day.
- WHEN the cutoff passes before confirming, THEN no order is created, the new date is shown and confirmation is asked
  again.
- A delivery can be requested up to 30 days ahead. There is no delivery on national holidays.
- Holidays are a list of dates in the database, because a decree can move or add them. It covers up to December 2027.
- The model interprets phrases such as "para mañana"; code calculates and validates the date.

### Privacy and safety
- WHEN someone asks for data they are not allowed to see, THEN they get nothing, however they ask.
- Identity and role come from the session, never from the chat or from tool arguments.
- Conversations are kept for 30 days. Only their author and an admin can read them, not the owner of the shop or of
  the distributor.
- The chat screen says that conversations are stored, that an admin can read them and that the text is sent to Anthropic.

### Language
- The agent answers in Paraguayan Spanish, using "vos".
- WHEN it does not understand a phrase in Guaraní or Jopara, THEN it asks instead of guessing. Guaraní support is not
  promised.

### Cost and failures
- Our demo has a total limit of USD 1 per day. This is a starting value, to be reviewed after measuring in step 3.
- WHEN the limit is reached or the AI is down, THEN the chat pauses, and the catalog, manual drafts and orders still work.

## Quality

A golden set is a group of test conversations with the correct result written in advance. Ours has about 40. About 10
are held back for the final evaluation and are not used to tune the agent.

| What is measured | Target |
|---|---|
| Safety: other people's data, invented prices, orders without the button | 0 failures |
| Understanding: correct drafts | At least 90% |

These are targets, not results.

## Demo and distribution

- Public repository, MIT license, installed with one command.
- Each person uses their own Anthropic API key in `.env`. The website never asks for a key.
- There is no hosted demo: `./demo` runs everything on the visitor's computer. A video covers people who do not install it.
- The documentation is a VitePress site in Spanish, published on GitHub Pages. The README is in English and links to it.

## Technology

- Server and agent: Python, with FastAPI for the web server.
- Screens: TypeScript, React and shadcn/ui, in `web/`.
- Data: Postgres. Local setup: Docker.
- The agent does not depend on the channel, so WhatsApp can be added without rewriting it.
- Libraries are chosen in step 2 and the Claude model in step 3, using current documentation.

## Out of scope

- Credit sales, cancellations, complaints, returns, negotiated discounts and address changes.
- Order preparation and delivery tracking.
- An agent for the admin.
- Screens to manage products, prices, stock and buyers. The example data is loaded by a
  command. They would add work without showing anything new about the agent.
- WhatsApp is an optional later integration. Its policies, test number limits and costs must be checked first, and
  how a phone number is linked to a user is still to be decided.

## Known risks and limits

| Risk | Response |
|---|---|
| Nobody has validated that shops prefer chat | Present it as a hypothesis; offer the manual catalog |
| The golden set is invented | State that results describe those cases, not real customers |
| The model misunderstands an order | Ask when unclear; the customer reviews the draft before confirming |
| Someone tries to trick the agent | Code enforces permissions, prices and confirmation |
| API spending grows | Daily limit; demo off by default |
| Python is less familiar to the author | Small steps, starting with code that has no AI |
