import { guaranies } from "@/lib/money"

export type SlipLine = {
  quantity: string
  product: string
  pack: string
  price: number
  subtotal: number
}

/** A proposal to review: the yellow copy of a paper order pad. */
export function OrderSlip({
  lines,
  total,
}: {
  lines: SlipLine[]
  total: number
}) {
  return (
    <section
      aria-label="Nota de pedido"
      className="relative rounded-sm bg-slip px-5 pt-7 pb-5 text-slip-foreground shadow-sm"
    >
      {/* The holes where the page was torn from the pad. */}
      <div
        aria-hidden
        className="absolute inset-x-0 top-0 h-1.5 bg-[radial-gradient(circle_at_center,var(--card)_2px,transparent_2.5px)] bg-size-[10px_6px]"
      />
      <div className="flex items-start justify-between gap-4">
        <p className="text-lg font-semibold">Nota de pedido</p>
        <p className="-rotate-3 rounded-sm border-2 border-stamp-pending px-2 py-0.5 font-mono text-sm font-semibold text-stamp-pending">
          Pendiente
        </p>
      </div>
      <ul className="mt-4">
        {lines.map((line) => (
          <li
            key={line.product}
            className="grid grid-cols-[4.5rem_1fr_auto] gap-x-2 border-t border-slip-foreground/20 py-2.5"
          >
            <span className="font-mono">{line.quantity}</span>
            <span>
              {line.product}
              <span className="block text-sm text-slip-muted">
                {line.pack}, {guaranies(line.price)}
              </span>
            </span>
            <span className="font-mono">{guaranies(line.subtotal)}</span>
          </li>
        ))}
      </ul>
      <p className="flex items-baseline justify-between border-t-2 border-slip-foreground pt-3">
        <span>Total</span>
        <span className="font-mono text-2xl font-semibold">
          {guaranies(total)}
        </span>
      </p>
      <p className="mt-3 text-sm text-slip-muted">
        No se descuenta stock hasta que confirmes.
      </p>
    </section>
  )
}
