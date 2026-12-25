import { X } from "lucide-react"
import type { ReactNode } from "react"

import type { Line } from "@/lib/api"
import { guaranies, quantity } from "@/lib/format"

/** The yellow copy of a paper order pad. The stamp turns green when the server has created the order. */
export function OrderSlip({
  lines,
  total,
  orderNumber,
  onRemove,
  disabled = false,
  children,
}: {
  lines: Line[]
  total: number
  orderNumber?: number
  onRemove?: (code: string) => void
  disabled?: boolean
  children?: ReactNode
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
        <div>
          <h2 className="text-lg font-semibold">Nota de pedido</h2>
          {orderNumber && (
            <p className="text-sm text-slip-muted">N.º {orderNumber}</p>
          )}
        </div>
        <p
          className={`-rotate-3 rounded-sm border-2 border-current px-2 py-0.5 font-mono text-sm font-semibold ${orderNumber ? "text-stamp-confirmed" : "text-stamp-pending"}`}
        >
          {orderNumber ? "Confirmado" : "Pendiente"}
        </p>
      </div>
      <ul className="mt-4">
        {lines.map((line) => (
          <li
            key={line.code}
            className="flex gap-x-2 border-t border-slip-foreground/20 py-2.5"
          >
            <span className="w-17 shrink-0 font-mono text-sm sm:w-[4.75rem] sm:text-base">
              {quantity(line.quantity, line.unit)}
            </span>
            <span className="flex-1">
              {line.name}
              <span className="block text-sm text-slip-muted">
                {line.unit === "box"
                  ? `caja de ${line.units_per_box}`
                  : "unidad"}
                , {guaranies(line.price)}
              </span>
            </span>
            <span className="font-mono text-sm sm:text-base">
              {guaranies(line.total)}
            </span>
            {onRemove && (
              <button
                type="button"
                aria-label={`Quitar ${line.name}`}
                disabled={disabled}
                onClick={() => onRemove(line.code)}
                className="-my-2.5 -mr-4 -ml-3 grid size-11 shrink-0 place-items-center rounded-lg text-slip-muted outline-none hover:bg-slip-foreground/10 focus-visible:ring-3 focus-visible:ring-slip-foreground/60"
              >
                <X aria-hidden className="size-4" />
              </button>
            )}
          </li>
        ))}
      </ul>
      <p className="flex items-baseline justify-between border-t-2 border-slip-foreground pt-3">
        <span>Total</span>
        <span className="font-mono text-2xl font-semibold">
          {guaranies(total)}
        </span>
      </p>
      {children}
    </section>
  )
}
