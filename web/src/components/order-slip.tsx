import { X } from "lucide-react"
import { type ReactNode, useEffect, useRef } from "react"

import type { Line, Order } from "@/lib/api"
import { guaranies, longDate, quantity } from "@/lib/format"
import { cn } from "@/lib/utils"

/** Keep a size together: never "9" on one line and "W" on the next. */
function together(name: string): string {
  return name.replace(/(\d) (?=\p{L}+)/gu, "$1\u00a0")
}

/** The order to review. Its status turns green when the server has created the order. */
export function OrderSlip({
  lines,
  total,
  orderNumber,
  buyer,
  onRemove,
  disabled = false,
  fill = false,
  takesFocus = false,
  children,
}: {
  lines: Line[]
  total: number
  orderNumber?: number
  /** Who ordered, when it is not the person looking at it. */
  buyer?: string
  onRemove?: (code: string) => void
  disabled?: boolean
  /** Take the whole height, with the total at the bottom. */
  fill?: boolean
  /** It has just replaced the button that was pressed, so the keyboard continues from here. */
  takesFocus?: boolean
  children?: ReactNode
}) {
  const section = useRef<HTMLElement>(null)
  useEffect(() => {
    if (takesFocus) section.current?.focus({ preventScroll: true })
  }, [takesFocus])

  return (
    <section
      ref={section}
      tabIndex={-1}
      data-slot="order-slip"
      aria-label="Nota de pedido"
      className={cn(
        "rounded-3xl border bg-card p-5 text-sm text-card-foreground shadow-sm outline-none",
        fill && "flex h-full flex-col"
      )}
    >
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-base font-semibold">Nota de pedido</h2>
          {orderNumber && (
            <p className="text-sm text-muted-foreground">N.º {orderNumber}</p>
          )}
          {buyer && <p className="text-sm text-muted-foreground">{buyer}</p>}
        </div>
        <p
          className={cn(
            "flex items-center gap-1.5 leading-6 font-medium",
            orderNumber ? "text-confirmed" : "text-pending"
          )}
        >
          <span aria-hidden className="size-2 rounded-full bg-current" />
          {orderNumber ? "Confirmado" : "Pendiente"}
        </p>
      </div>
      <ul
        aria-label="Productos"
        // It scrolls when the order is long, so the keyboard has to reach it.
        tabIndex={fill ? 0 : undefined}
        className={cn("mt-4", fill && "min-h-0 scroll-fade-b overflow-y-auto")}
      >
        {lines.map((line) => (
          <li key={line.code} className="border-t py-2">
            <span className="flex justify-between gap-2">
              <span className="font-medium">{together(line.name)}</span>
              {onRemove && (
                <button
                  type="button"
                  aria-label={`Quitar ${line.name}`}
                  disabled={disabled}
                  onClick={() => onRemove(line.code)}
                  className="-my-3 -mr-3.5 grid size-11 shrink-0 place-items-center rounded-lg text-muted-foreground outline-none hover:text-foreground"
                >
                  <X aria-hidden className="size-4" />
                </button>
              )}
            </span>
            <span className="flex items-baseline justify-between gap-2">
              <span className="text-muted-foreground">
                <span className="text-foreground tabular-nums">
                  {quantity(line.quantity, line.unit)}
                </span>
                {line.unit === "box" && ` de ${line.units_per_box}`} ×{" "}
                {guaranies(line.price)}
              </span>
              <span className="tabular-nums">{guaranies(line.total)}</span>
            </span>
          </li>
        ))}
      </ul>
      {fill && <div aria-hidden className="min-h-0 flex-1 border-t" />}
      <p className="flex items-baseline justify-between border-t pt-4">
        <span>
          Total
          <span className="text-muted-foreground">
            , {lines.length} {lines.length === 1 ? "producto" : "productos"}
          </span>
        </span>
        <span className="text-2xl font-semibold tabular-nums">
          {guaranies(total)}
        </span>
      </p>
      {children}
    </section>
  )
}

/** An order that exists. */
export function ConfirmedSlip({
  order,
  buyer,
  fill,
  takesFocus,
}: {
  order: Order
  buyer?: string
  fill?: boolean
  takesFocus?: boolean
}) {
  return (
    <OrderSlip
      lines={order.lines}
      total={order.total}
      orderNumber={order.number}
      buyer={buyer}
      fill={fill}
      takesFocus={takesFocus}
    >
      <p role="status" className="mt-3">
        Pedido confirmado. Entrega: {longDate(order.delivery_date)}.
      </p>
    </OrderSlip>
  )
}
