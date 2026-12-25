# Design direction

The visual direction of the screens in `web/`. It was first made for an earlier project of the same author. The colors are
CSS variables in `web/src/index.css`, and the theme follows the light or dark setting of the device.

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
2. **Green means "a person confirms".** Use it for the confirm button, the confirmed stamp and human steps. Never for
   decoration or other buttons.
3. **"Nothing has happened yet" is good news.** Say it calmly next to the button, never in red. Keep red for real errors.
4. **Show who did each step** with a shape and a word, not only a color: hollow circle for the model,
   square for code, green circle for a person.
5. **The total is the largest figure.** Every line shows quantity, unit price and subtotal.
6. **The stamp follows the server.** It changes only after the server accepts the action, never on click alone.

## Colors

| Role | Light | Dark | shadcn/ui variable |
|---|---|---|---|
| Page | `#fafafa` | `#141415` | `--background` |
| Card | `#ffffff` | `#19191b` | `--card` |
| Raised surface | `#f1f1f2` | `#232325` | `--muted` |
| Text | `#171717` | `#ededed` | `--foreground` |
| Secondary text | `#525252` | `#a8a8ad` | `--muted-foreground` |
| Hairline | text at 9% | text at 11% | `--border` |
| Human accent (text, icons) | `#1e6b3c` | `#7fd09b` | custom: `--human` |
| Confirm button | `#1e6b3c`, white text | same | custom: `--confirm` |
| Input border | text at 50% | same | `--input` |
| Error (text, border) | `#b42318` | `#ff9a90` | `--destructive` |
| Slip | `#ffe58a` | `#efd27a` | custom: `--slip` |
| Slip text | `#2a2410` | same | custom: `--slip-foreground` |
| Slip secondary text | `#5f4f18` | same | custom: `--slip-muted` |
| Stamp, pending | `#744a00` | same | custom: `--stamp-pending` |
| Stamp, confirmed | `#1a5e34` | same | custom: `--stamp-confirmed` |

The slip stays yellow paper in dark mode.

## Type, spacing and shape

- **Instrument Sans** for the interface, **IBM Plex Mono** for quantities, amounts on the slip and the stamp.
- Weights 400 and 500, with 600 only for the wordmark, the slip title and the stamp.
- Body 16px, secondary text 14px, slip total 24 to 28px.
- Spacing in steps of 4px. Touch targets at least 44px tall.
- Radius: 16px window, 12px messages, 8px controls, 4px slip and stamp.
- Motion: 150 to 200ms, only as feedback. None when the user prefers reduced motion.
- Amounts never break across lines: `₲` and the number are joined by a non-breaking space.

## Credit

Direction made with [unslop](https://github.com/heydamir/unslop) by Damir Sokolovsky
([@heydamir](https://x.com/heydamir)), CC BY 4.0.
