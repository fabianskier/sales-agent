import { useState } from "react"

import { Button } from "@/components/ui/button"
import { logOut, type Me } from "@/lib/api"

const ROLES = {
  buyer: "cuenta de compras",
  owner: "cuenta titular del comercio",
  admin: "administración",
}

export function Home({ me, onLogout }: { me: Me; onLogout: () => void }) {
  const [failed, setFailed] = useState(false)

  async function leave() {
    try {
      await logOut()
      onLogout()
    } catch {
      setFailed(true) // Still logged in: do not pretend otherwise.
    }
  }

  return (
    <div className="min-h-svh">
      <header className="flex items-center justify-between gap-4 border-b bg-card py-2 pr-3 pl-6">
        <p className="text-lg font-semibold">Pedidos mayoristas</p>
        <div className="flex items-center gap-3">
          {me.shop && (
            <p className="text-sm text-muted-foreground max-sm:hidden">
              {me.shop}
            </p>
          )}
          <Button variant="ghost" className="h-11 px-3" onClick={leave}>
            Salir
          </Button>
        </div>
      </header>
      <main className="mx-auto max-w-2xl px-6 py-12">
        {failed && (
          <p role="alert" className="mb-6 text-destructive">
            No pudimos cerrar la sesión. Probá de nuevo.
          </p>
        )}
        <h1 className="text-2xl font-medium">Hola, {me.name}</h1>
        <p className="mt-2 text-muted-foreground">
          Entraste como {me.username} ({ROLES[me.role]}). El catálogo y el chat
          todavía no están en esta pantalla.
        </p>
      </main>
    </div>
  )
}
