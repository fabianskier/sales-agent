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

/** The draft as a slip to review, with the only button that creates an order. */
export function DraftPanel({
  draft,
  disabled,
  onChange,
  onOrder,
  onAnswer,
  onError,
}: {
  draft: Draft
  disabled: boolean
  onChange: (draft: Draft) => void
  onOrder: (order: Order, draft: Draft) => void
  /** The server answered: prices or stock may have changed. */
  onAnswer: () => void
  onError: (error: unknown) => void
}) {
  const [working, setWorking] = useState(false)
  const busy = working || disabled
  const [confirming, setConfirming] = useState(false)
  // It belongs to one version of the draft: when the draft changes, it is no longer true.
  const [notice, setNotice] = useState({ version: -1, text: "" })

  async function change(request: Promise<Draft>) {
    setWorking(true)
    try {
      onChange(await request)
    } catch (error) {
      onError(error)
    }
    setWorking(false)
  }

  async function confirm() {
    setWorking(true)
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
    setWorking(false)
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
          className="[&_select]:h-11 [&_select]:rounded-sm [&_select]:border-slip-foreground/60 [&_select]:bg-transparent [&_svg]:text-slip-foreground"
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
        className="mt-4 h-12 w-full rounded-sm bg-confirm text-white hover:bg-confirm/90"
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
