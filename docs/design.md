# Design direction

The screens in `web/` use shadcn/ui with its `rhea` style, the neutral theme and the blue accent, and the chat follows its
[AI Elements](https://ui.shadcn.com/docs/ai-elements) patterns. The theme follows the light or dark setting of the device.

On a wide screen there are three columns: the conversations, the chat and the order slip, so the total and the confirm button
stay in sight. On a phone the slip goes at the end of the chat and the conversations open from the menu. The owner
and the admin also have a list of orders, with the chosen one in the same slip. Next to the
login there are phrases that customers write; on a phone, only the form.

## Direction

- **Product:** takes orders from small grocery stores and leaves them ready to confirm.
- **Character:** direct, orderly, trustworthy.
- **World:** the messages that a shop sends to its seller.
- **Moment:** the order slip, always in sight, with the largest figure on the screen: the total.
- **Signature:** a status that changes from "Pendiente" to "Confirmado" when a person confirms.

**Decision (2026-12-25):** the slip is a neutral card, like the rest of the interface. Until then it was the yellow copy of a
paper order pad, with a stamp. In a gray interface it looked like a piece of another design. Chosen over a panel without a
card and over light gray paper, because it fits the interface and is still a separate object to review.

## Rules

1. **Color means something.** Blue is the main action, amber is an order to review and green is a confirmed order. Red is only
   for real errors. Nothing else is colored.
2. **Confirm is the only wide button after logging in.** It says the total, so nobody confirms without seeing it.
3. **"Nothing has happened yet" is good news.** Say it calmly next to the button, never in red. Keep red for real errors.
4. **Show what the agent did** above each answer: one line per tool, which opens to show what the model asked for and what
   the code returned.
5. **The total is the largest figure**, next to how many products there are, because a long list scrolls. Every line shows
   quantity, price and subtotal.
6. **The status follows the server.** It changes only after the server accepts the action, never on click alone.

## Keyboard and touch

- Focus is always visible. Inside the slip it is a strong outline, because those controls change or create
  the order.
- When a button disappears after pressing it, focus goes to what replaced it: the confirmed order or the message field.
- On touch screens, everything that can be pressed is at least 44px tall.

## Colors of the status

| Role | Light | Dark | Variable |
|---|---|---|---|
| Pending | `#8a5a00` | `#e6b95c` | `--pending` |
| Confirmed | `#1a6b3a` | `#7dd3a0` | `--confirmed` |

The color always comes with its word, so it does not depend on seeing it. Amounts use Geist with digits of equal width, so
they line up. IBM Plex Mono is only for the agent's data.

## Credit

Direction made with [unslop](https://github.com/heydamir/unslop) by Damir Sokolovsky
([@heydamir](https://x.com/heydamir)), CC BY 4.0.
