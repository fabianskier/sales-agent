# Design direction

The screens in `web/` use shadcn/ui with its `rhea` style, the neutral theme and the blue accent, and the chat follows its
[AI Elements](https://ui.shadcn.com/docs/ai-elements) patterns. The theme follows the light or dark setting of the device.

Only the order slip has its own look. It was first designed for an earlier project of the same author.

## Direction

- **Product:** takes orders from small grocery stores and leaves them ready to confirm.
- **Character:** direct, orderly, trustworthy.
- **World:** the warehouse and the paper order pad.
- **Moment:** the order looks like the yellow copy from an order pad. It is the only strong color on the screen.
- **Signature:** a stamp that changes from "Pendiente" to "Confirmado" when a person confirms.

**Decision (2026-12-22):** chosen over four alternatives (shipping label, neighborhood store, ledger, messaging) because it
is the cleanest and explains "proposal, then approval" on its own. Keep it clean: before adding an element, try removing
one.

## Rules

1. **Yellow means "a proposal to review".** Use it only for the slip.
2. **Green means "a person confirms".** Use it for the confirm button, the confirmed stamp. Never for
   decoration or other buttons.
3. **"Nothing has happened yet" is good news.** Say it calmly next to the button, never in red. Keep red for real errors.
4. **Show what the agent did** above each answer: one line per tool, which opens to show what the model asked for and what
   the code returned.
5. **The total is the largest figure.** Every line shows quantity, unit price and subtotal.
6. **The stamp follows the server.** It changes only after the server accepts the action, never on click alone.

## Colors of the slip

| Role | Light | Dark | shadcn/ui variable |
|---|---|---|---|
| Confirm button | `#1e6b3c`, white text | same | custom: `--confirm` |
| Slip | `#ffe58a` | `#efd27a` | custom: `--slip` |
| Slip text | `#2a2410` | same | custom: `--slip-foreground` |
| Slip secondary text | `#5f4f18` | same | custom: `--slip-muted` |
| Stamp, pending | `#744a00` | same | custom: `--stamp-pending` |
| Stamp, confirmed | `#1a5e34` | same | custom: `--stamp-confirmed` |

The slip stays yellow paper in dark mode. Quantities and amounts use IBM Plex Mono; everything else uses Geist.

## Credit

Direction made with [unslop](https://github.com/heydamir/unslop) by Damir Sokolovsky
([@heydamir](https://x.com/heydamir)), CC BY 4.0.
