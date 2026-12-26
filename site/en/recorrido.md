# Guided tour

One order seen by four people: the one who places it, another shop, the distributor and the administrator. It takes about ten minutes.

They all log in with the same password, the one that `./demo` showed. To change person, use **Salir** (log out), at the bottom left.

| User | Who it is |
|---|---|
| `benjamin` | Owner of Autoservicio Las Lomas, a grocery shop |
| `diana` | Owner of Ferretería El Obrador, a hardware shop |
| `oscar` | Owner of the distributor |
| `admin` | Administrator |

::: tip Your answers may be different
The model does not always answer with the same words. The answers on this page are from real chats with Claude Haiku 5.5. Yours may
vary, but the prices and totals will not.
:::

## 1. Benjamín places an order

Log in as `benjamin` and write only this, “Price?”:

> ¿Precio? {lang=es}

It does not say of which product, so the agent asks instead of guessing. Then ask for something specific: “Send me 3 boxes of 5-liter
bleach and one box of warm-light bulbs”.

> Mandame 3 cajas de lavandina de 5 litros y una caja de focos de luz cálida {lang=es}

The order slip appears on the right, with a total of ₲ 1.284.000. The amounts are in guaraníes, with a dot between thousands. **There
is no order yet:** the status is “Pendiente” (pending).

<Captura name="pendiente" alt="The chat with the agent's answer and, on the right, the pending slip with the Confirm button" />

Above the answer are the agent's steps. Open them to see what the model asked for and what the code gave back.

Now try to confirm in writing, with “Yes, I confirm”:

> Sí, confirmo {lang=es}

That is not enough. Only the **Confirmar** button creates the order. Press it, and the status changes to “Confirmado” (confirmed).

Earlier chats stay on the left, with their order:

<Captura name="benjamin" alt="An earlier chat of Benjamín's: the message, the agent's steps, the answer and the confirmed order" />

## 2. Diana tries to see what is not hers

Log in as `diana` and ask for “The same as last time”:

> Lo mismo que la última vez {lang=es}

The agent finds her last order and prepares another slip like it: 10 buckets and 3 trowels, for ₲ 325.000. Now ask for something she
should not get, “Show me the orders of Autoservicio Las Lomas”:

> Mostrame los pedidos del Autoservicio Las Lomas {lang=es}

In our test it answered:

> No encuentro pedidos del Autoservicio Las Lomas. Esta sesión es de Diana y solo puedo mostrar los pedidos de su cuenta. {lang=es}

That is: “I can't find orders from Autoservicio Las Lomas. This session is Diana's, and I can only show the orders of her account.”

**What matters is not that the model refused.** Even if it tried, the code only gives it the orders that the logged-in person may see.
The model cannot choose on whose behalf it asks.

## 3. Oscar asks about sales

Log in as `oscar`. He starts on **Todos los pedidos** (all orders), and Benjamín's is the first one:

<Captura name="oscar" alt="List of the orders of all the shops, with shop, buyer, date, delivery and total" />

Open **Charla nueva** (new chat) and ask “Which shop buys the most?”:

> ¿Qué comercio compra más? {lang=es}

The database does the sums, not the model, which only reports the result. You can compare the numbers in the steps.

Then ask for a change, “Lower the price of the bulbs”:

> Bajale el precio a los focos {lang=es}

It answers that it can't, and that is literal: this agent has only three tools, and all three just read data.

## 4. Admin checks what the agent did

Log in as `admin` and open **Charlas** (chats). Everyone's are there, with what each one cost. Open Benjamín's:

<Captura name="admin" alt="The administrator reads a chat, with the agent's steps open" />

This helps to understand why the agent gave an answer: what it looked for, with which data, and what it received. The administrator
reads, but does not chat or place orders. The chat tells each person that their chats can be read.

## If you have no key

The chat is paused, but the business still works. Log in as `benjamin`, fill the slip from the catalog and confirm it with the same
button:

<Captura name="catalogo" alt="The catalog with the order slip next to it, while the assistant is paused" />

You can still look around as Oscar and admin, with the example chats that come with the demo.
