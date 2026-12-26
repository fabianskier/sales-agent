import { useEffect, useState } from "react"

import { LoggedOut } from "@/lib/api"

const REFRESH_MS = 10_000

/** Read something now and every few seconds while the page is in sight, so what is new appears on its own. */
export function useLatest<T>(read: () => Promise<T>, onLogout: () => void) {
  const [latest, setLatest] = useState<T | null>(null)
  const [offline, setOffline] = useState(false)

  useEffect(() => {
    let active = true
    async function refresh() {
      if (document.hidden) return
      try {
        const answer = await read()
        if (!active) return
        setLatest(answer)
        setOffline(false)
      } catch (error) {
        if (!active) return
        if (error instanceof LoggedOut) onLogout()
        else setOffline(true)
      }
    }
    refresh()
    const timer = setInterval(refresh, REFRESH_MS)
    document.addEventListener("visibilitychange", refresh)
    return () => {
      active = false
      clearInterval(timer)
      document.removeEventListener("visibilitychange", refresh)
    }
  }, [read, onLogout])

  return { latest, offline, setOffline }
}
