import { ArrowLeft } from "lucide-react"
import { useRef, useState } from "react"

import { ConfirmedSlip } from "@/components/order-slip"
import { RecordList } from "@/components/record-list"
import { Thread } from "@/components/thread"
import { Button } from "@/components/ui/button"
import {
  type CustomerSummary,
  type Entry,
  getAllChats,
  getAnyChat,
  LoggedOut,
} from "@/lib/api"
import { dateAndTime, dollars } from "@/lib/format"
import { useLatest } from "@/lib/use-latest"

/** Every customer's conversations, for the admin: what they asked, what the agent did and what it cost. */
export function AllChats({
  isWide,
  onLogout,
}: {
  isWide: boolean
  onLogout: () => void
}) {
  const { latest, offline, setOffline } = useLatest(getAllChats, onLogout)
  const [opened, setOpened] = useState<{ id: string; entries: Entry[] }>()
  const heading = useRef<HTMLHeadingElement>(null)
  const back = useRef<HTMLButtonElement>(null)

  async function open(id: string) {
    try {
      // Always read again: the customer may still be writing.
      setOpened({ id, entries: await getAnyChat(id) })
      setOffline(false)
      requestAnimationFrame(() => back.current?.focus())
    } catch (error) {
      if (error instanceof LoggedOut) return onLogout()
      setOffline(true)
    }
  }

  function goBack() {
    setOpened(undefined)
    requestAnimationFrame(() => heading.current?.focus())
  }

  const summary = latest?.find((chat) => chat.id === opened?.id)
  const order = opened?.entries.findLast((entry) => entry.order)?.order

  return (
    <>
      <main className="mx-auto flex min-h-0 w-full max-w-3xl min-w-0 flex-1 flex-col">
        {opened ? (
          <>
            <div className="flex items-center gap-3 border-b px-3 py-2 text-sm">
              <Button
                ref={back}
                variant="ghost"
                className="size-11"
                aria-label="Volver a las charlas"
                onClick={goBack}
              >
                <ArrowLeft aria-hidden />
              </Button>
              {summary && (
                <h2 className="min-w-0">
                  <span className="block truncate font-medium">
                    {who(summary)}
                  </span>
                  <span className="block text-muted-foreground">
                    {dateAndTime(summary.updated_at)}
                    {Number(summary.cost_usd) > 0 &&
                      `, costó ${dollars(summary.cost_usd)}`}
                  </span>
                </h2>
              )}
            </div>
            <div className="min-h-0 flex-1">
              <Thread
                key={opened.id}
                entries={opened.entries}
                shownOrder={isWide ? order?.number : undefined}
              />
            </div>
          </>
        ) : (
          <RecordList
            title="Charlas"
            empty="Todavía no hay charlas."
            rows={latest?.map((chat) => ({
              id: chat.id,
              title: chat.title || "Pedido desde el catálogo",
              details: [who(chat), dateAndTime(chat.updated_at)],
              figure: Number(chat.cost_usd) > 0 ? dollars(chat.cost_usd) : null,
              note: chat.order_number
                ? `Pedido N.º ${chat.order_number}`
                : "Sin pedido",
            }))}
            selected={null}
            offline={offline}
            heading={heading}
            onOpen={(id) => open(String(id))}
          />
        )}
      </main>
      {isWide && order && (
        <aside
          aria-label="Pedido de la charla"
          className="w-[clamp(20rem,30vw,27rem)] shrink-0 py-4 pr-4"
        >
          <ConfirmedSlip order={order} fill />
        </aside>
      )}
    </>
  )
}

function who({ buyer, shop }: CustomerSummary): string {
  return `${buyer}, ${shop ?? "la distribuidora"}`
}
