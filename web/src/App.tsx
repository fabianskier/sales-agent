import { useCallback, useEffect, useState } from "react"

import { Button } from "@/components/ui/button"
import { Spinner } from "@/components/ui/spinner"
import { getMe, type Me } from "@/lib/api"
import { Home } from "@/screens/home"
import { Login } from "@/screens/login"

type State = "loading" | "offline" | { me: Me | null }

function load(): Promise<State> {
  return getMe().then(
    (me) => ({ me }),
    () => "offline"
  )
}

export function App() {
  const [state, setState] = useState<State>("loading")

  useEffect(() => {
    load().then(setState)
  }, [])

  const leave = useCallback(() => setState({ me: null }), [])

  if (state === "loading") {
    return (
      <div className="grid min-h-svh place-items-center">
        <Spinner aria-label="Cargando" className="size-6 text-primary" />
      </div>
    )
  }
  if (state === "offline") {
    return (
      <div className="grid min-h-svh place-content-center justify-items-center gap-4 p-6">
        <p>No pudimos conectarnos con el servidor.</p>
        <Button onClick={() => load().then(setState)}>Probar de nuevo</Button>
      </div>
    )
  }
  if (state.me === null) {
    return <Login onLogin={(me) => setState({ me })} />
  }
  return <Home me={state.me} onLogout={leave} />
}
