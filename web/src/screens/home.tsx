import { useCallback, useEffect, useState } from "react"

import { Catalog } from "@/components/catalog"
import { DraftPanel } from "@/components/draft-panel"
import { Button } from "@/components/ui/button"
import {
  type Draft,
  getDraft,
  LoggedOut,
  logOut,
  type Me,
  type Order,
} from "@/lib/api"
import { guaranies } from "@/lib/format"

export function Home({ me, onLogout }: { me: Me; onLogout: () => void }) {
  const [problem, setProblem] = useState<string | null>(null)

  const onError = useCallback(
    (error: unknown) => {
      if (error instanceof LoggedOut) onLogout()
      else setProblem("No pudimos conectarnos. Probá de nuevo en un momento.")
    },
    [onLogout]
  )

  async function leave() {
    try {
      await logOut()
      onLogout()
    } catch {
      setProblem("No pudimos cerrar la sesión. Probá de nuevo.")
    }
  }

  return (
    <div className="min-h-svh bg-card">
      <header className="flex items-center justify-between gap-4 border-b py-2 pr-3 pl-6">
        <p className="text-lg font-semibold">Pedidos mayoristas</p>
        <div className="flex items-center gap-3">
          <p className="text-sm text-muted-foreground max-sm:hidden">
            {me.shop ? `${me.name}, ${me.shop}` : me.name}
          </p>
          <Button variant="ghost" className="h-11 px-3" onClick={leave}>
            Salir
          </Button>
        </div>
      </header>
      {problem && (
        <p
          role="alert"
          className="flex items-center justify-between gap-4 border-b px-6 py-2 text-destructive"
        >
          {problem}
          <Button
            variant="ghost"
            className="h-11 px-3"
            onClick={() => setProblem(null)}
          >
            Cerrar
          </Button>
        </p>
      )}
      {me.role === "admin" ? (
        <p className="p-6">
          La cuenta de administración no hace pedidos. Entrá con el usuario de
          un comercio.
        </p>
      ) : (
        <Ordering onError={onError} />
      )}
    </div>
  )
}

function Ordering({ onError }: { onError: (error: unknown) => void }) {
  const [draft, setDraft] = useState<Draft | null>(null)
  const [order, setOrder] = useState<Order | null>(null)
  const [stockVersion, setStockVersion] = useState(0)

  useEffect(() => {
    getDraft().then(setDraft, onError)
  }, [onError])

  if (draft === null) return null

  function change(next: Draft) {
    setDraft(next)
    setOrder(null) // Starting another order puts the confirmed one away.
  }

  return (
    <main className="mx-auto grid max-w-6xl grid-cols-[minmax(0,1fr)] lg:grid-cols-[minmax(0,1fr)_27rem]">
      <div className="px-6 py-8 max-lg:pb-4 lg:border-r">
        <Catalog
          draft={draft}
          stockVersion={stockVersion}
          onChange={change}
          onError={onError}
        />
      </div>
      <div
        id="note"
        className="px-6 py-8 max-lg:pb-24 lg:sticky lg:top-0 lg:self-start"
      >
        <DraftPanel
          draft={draft}
          order={order}
          onChange={change}
          onOrder={(confirmed, next) => {
            setOrder(confirmed)
            setDraft(next)
          }}
          onAnswer={() => setStockVersion((version) => version + 1)}
          onError={onError}
        />
      </div>
      {draft.lines.length > 0 && (
        <a
          href="#note"
          className="fixed inset-x-0 bottom-0 flex h-14 items-center justify-between bg-slip px-6 text-slip-foreground lg:hidden"
        >
          Ver nota de pedido
          <span className="font-mono font-semibold">
            {guaranies(draft.total)}
          </span>
        </a>
      )}
    </main>
  )
}
