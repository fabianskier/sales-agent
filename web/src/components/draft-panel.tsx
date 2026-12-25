import { useState } from "react"

import { OrderSlip } from "@/components/order-slip"
import { Button } from "@/components/ui/button"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import { Spinner } from "@/components/ui/spinner"
import {
  type Confirmation,
  confirmDraft,
  type Draft,
  LoggedOut,
  type Order,
  removeLine,
  setDelivery,
} from "@/lib/api"
import { guaranies, longDate } from "@/lib/format"

const REASONS: Record<string, string> = {
  draft_changed:
    "La nota cambió en otra pantalla. Esta es la actual: revisala y confirmá de nuevo.",
  draft_empty: "La nota está vacía. Agregá un producto para pedir.",
  delivery_changed:
    "Ya no llegamos a la fecha anterior. Revisá la nueva entrega y confirmá de nuevo.",
  price_changed: "Cambió un precio. Revisá el nuevo total y confirmá de nuevo.",
  not_enough_stock: "Ya no hay stock suficiente.",
}

function explain({ reason, shortages, draft }: Confirmation): string {
  const missing = shortages.map(({ code, available }) => {
    const name = draft.lines.find((line) => line.code === code)?.name ?? code
    return ` De ${name} quedan ${available} unidades.`
  })
  return `No creamos el pedido. ${REASONS[reason ?? ""] ?? ""}${missing.join("")}`
}

export function DraftPanel({
  draft,
  order,
  onChange,
  onOrder,
  onAnswer,
  onError,
}: {
  draft: Draft
  order: Order | null
  onChange: (draft: Draft) => void
  onOrder: (order: Order, draft: Draft) => void
  /** The server answered: prices or stock may have changed. */
  onAnswer: () => void
  onError: (error: unknown) => void
}) {
  const [busy, setBusy] = useState(false)
  const [confirming, setConfirming] = useState(false)
  // It belongs to one version of the draft: when the draft changes, it is no longer true.
  const [notice, setNotice] = useState({ version: -1, text: "" })

  async function change(request: Promise<Draft>) {
    setBusy(true)
    try {
      onChange(await request)
    } catch (error) {
      onError(error)
    }
    setBusy(false)
  }

  async function confirm() {
    setBusy(true)
    setConfirming(true)
    try {
      const result = await confirmDraft(draft.version)
      onAnswer()
      if (result.order) {
        onOrder(result.order, result.draft)
      } else {
        setNotice({ version: result.draft.version, text: explain(result) })
        onChange(result.draft)
      }
    } catch (error) {
      if (error instanceof LoggedOut) {
        onError(error)
      } else {
        setNotice({
          version: draft.version,
          text: "No sabemos si el pedido se confirmó. Apretá Confirmar de nuevo: no se va a duplicar.",
        })
      }
    }
    setConfirming(false)
    setBusy(false)
  }

  if (order) {
    return (
      <OrderSlip
        lines={order.lines}
        total={order.total}
        orderNumber={order.number}
      >
        <p role="status" className="mt-3">
          Pedido confirmado. Llega el {longDate(order.delivery_date)}.
        </p>
      </OrderSlip>
    )
  }

  if (draft.lines.length === 0) {
    return (
      <section
        aria-label="Nota de pedido"
        className="rounded-sm border border-dashed border-input px-5 py-10 text-center"
      >
        <h2 className="font-medium">Tu nota está vacía</h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Agregá productos del catálogo y acá vas a ver el total.
        </p>
      </section>
    )
  }

  const chosen = draft.delivery_date ?? ""
  const options = draft.delivery_options.includes(chosen)
    ? draft.delivery_options
    : [...draft.delivery_options, chosen].sort()

  return (
    <OrderSlip
      lines={draft.lines}
      total={draft.total}
      disabled={busy}
      onRemove={(code) => change(removeLine(code))}
    >
      <label className="mt-4 flex flex-wrap items-center justify-between gap-2">
        Entrega
        <NativeSelect
          value={chosen}
          disabled={busy}
          onChange={(event) => change(setDelivery(event.target.value))}
          className="[&_select]:h-11 [&_select]:border-slip-foreground/60 [&_select]:bg-transparent [&_svg]:text-slip-foreground"
        >
          {options.map((date) => (
            <NativeSelectOption key={date} value={date}>
              {longDate(date)}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      </label>
      {notice.version === draft.version && (
        <p
          role="alert"
          className="mt-4 rounded-sm border-2 border-slip-foreground/60 px-3 py-2"
        >
          {notice.text}
        </p>
      )}
      <Button
        className="mt-4 h-12 w-full bg-confirm text-base text-white hover:bg-confirm/90"
        disabled={busy}
        onClick={confirm}
      >
        {confirming && <Spinner aria-hidden />}
        Confirmar pedido por {guaranies(draft.total)}
      </Button>
      <p className="mt-3 text-sm text-slip-muted">
        No se descuenta stock hasta que confirmes.
      </p>
    </OrderSlip>
  )
}
