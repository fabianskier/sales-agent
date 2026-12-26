import { ArrowLeft } from "lucide-react"
import { useRef, useState } from "react"

import { ConfirmedSlip } from "@/components/order-slip"
import { RecordList } from "@/components/record-list"
import { Button } from "@/components/ui/button"
import { getOrder, getOrders, LoggedOut, type Me, type Order } from "@/lib/api"
import { dateAndTime, guaranies, shortDay } from "@/lib/format"
import { useLatest } from "@/lib/use-latest"

/** The orders of one shop, for its owner, or of every shop, for the distributor. The server decides which ones. */
export function Orders({
  me,
  isWide,
  onLogout,
}: {
  me: Me
  isWide: boolean
  onLogout: () => void
}) {
  const { latest, offline, setOffline } = useLatest(getOrders, onLogout)
  const [selected, setSelected] = useState<number | null>(null)
  // Orders never change, so each one is read once.
  const [details, setDetails] = useState<Record<number, Order>>({})
  const heading = useRef<HTMLHeadingElement>(null)
  const seesEveryShop = me.shop === null

  async function open(number: number) {
    setSelected(number)
    if (details[number]) return
    try {
      const order = await getOrder(number)
      setDetails((now) => ({ ...now, [number]: order }))
      setOffline(false)
    } catch (error) {
      if (error instanceof LoggedOut) return onLogout()
      setSelected(null)
      setOffline(true)
    }
  }

  function goBack() {
    setSelected(null)
    // The button that was pressed is gone, so the keyboard continues from the list.
    requestAnimationFrame(() => heading.current?.focus())
  }

  const summary = latest?.find((order) => order.number === selected)
  const detail = selected === null ? undefined : details[selected]
  const slip = detail && summary && (
    <ConfirmedSlip
      key={detail.number}
      order={detail}
      buyer={
        seesEveryShop ? `${summary.buyer}, ${summary.shop}` : summary.buyer
      }
      fill={isWide}
      takesFocus={!isWide}
    />
  )

  return (
    <>
      <main className="mx-auto flex min-h-0 w-full max-w-3xl min-w-0 flex-1 flex-col">
        {!isWide && selected !== null ? (
          <div className="overflow-y-auto p-5">
            <Button variant="ghost" className="mb-3 h-11" onClick={goBack}>
              <ArrowLeft aria-hidden />
              Volver a los pedidos
            </Button>
            {slip}
          </div>
        ) : (
          <RecordList
            title={seesEveryShop ? "Todos los pedidos" : "Pedidos del comercio"}
            empty="Todavía no hay pedidos."
            rows={latest?.map((order) => ({
              id: order.number,
              title: seesEveryShop ? order.shop : order.buyer,
              details: [
                seesEveryShop
                  ? `N.º ${order.number}, ${order.buyer}`
                  : `N.º ${order.number}`,
                dateAndTime(order.created_at),
              ],
              figure: guaranies(order.total),
              note: `Entrega ${shortDay(order.delivery_date)}`,
            }))}
            selected={selected}
            offline={offline}
            heading={heading}
            onOpen={(id) => open(Number(id))}
          />
        )}
      </main>
      {isWide && (
        <aside
          aria-label="Pedido elegido"
          className="w-[clamp(20rem,30vw,27rem)] shrink-0 py-4 pr-4"
        >
          {slip || (
            <div className="flex h-full items-center justify-center rounded-3xl border border-dashed p-8 text-center text-sm text-muted-foreground">
              Elegí un pedido para ver sus productos.
            </div>
          )}
        </aside>
      )}
    </>
  )
}
