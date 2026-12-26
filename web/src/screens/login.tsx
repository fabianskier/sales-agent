import { useRef, useState, type SubmitEvent } from "react"

import { Brand } from "@/components/brand"
import { Phrases } from "@/components/phrases"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Spinner } from "@/components/ui/spinner"
import { logIn, type Me } from "@/lib/api"

const REJECTED = {
  title: "Usuario o contraseña incorrectos",
  text: "Después de 5 intentos fallidos hay que esperar 15 minutos.",
}
const OFFLINE = {
  title: "No pudimos conectarnos",
  text: "Probá de nuevo en un momento.",
}

export function Login({ onLogin }: { onLogin: (me: Me) => void }) {
  const [error, setError] = useState<typeof REJECTED | null>(null)
  const [sending, setSending] = useState(false)
  const [visible, setVisible] = useState(false)
  const password = useRef<HTMLInputElement>(null)

  async function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setSending(true)
    setError(null)
    try {
      const me = await logIn(
        String(form.get("username")),
        String(form.get("password"))
      )
      if (me) return onLogin(me)
      setError(REJECTED)
      password.current?.select()
    } catch {
      setError(OFFLINE)
    }
    setSending(false)
  }

  return (
    <div className="flex min-h-svh flex-col lg:grid lg:grid-cols-[3fr_2fr]">
      <Phrases />
      <main className="flex flex-1 flex-col px-6 py-8 sm:px-10 lg:px-16 lg:py-10">
        <p className="font-semibold">
          <Brand />
        </p>
        <div className="flex flex-1 flex-col justify-center py-10">
          <div className="w-full max-w-sm">
            <h1 className="text-3xl leading-tight font-medium text-balance">
              Pedí como le escribís a tu vendedor
            </h1>
            <p className="mt-3 text-muted-foreground">
              Entrá con el usuario de tu comercio
            </p>
            <form onSubmit={submit} className="mt-8">
              <FieldGroup>
                {error && (
                  <Alert variant="destructive">
                    <AlertTitle>{error.title}</AlertTitle>
                    <AlertDescription>{error.text}</AlertDescription>
                  </Alert>
                )}
                <Field>
                  <FieldLabel htmlFor="username">Usuario</FieldLabel>
                  <Input
                    id="username"
                    name="username"
                    className="h-11"
                    autoComplete="username"
                    autoCapitalize="none"
                    spellCheck={false}
                    autoFocus
                    required
                  />
                </Field>
                <Field>
                  <FieldLabel htmlFor="password">Contraseña</FieldLabel>
                  <div className="relative">
                    <Input
                      ref={password}
                      id="password"
                      name="password"
                      className="h-11 pr-20"
                      type={visible ? "text" : "password"}
                      autoComplete="current-password"
                      required
                    />
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      className="absolute inset-y-0 right-1.5 my-auto"
                      aria-label={
                        visible ? "Ocultar contraseña" : "Mostrar contraseña"
                      }
                      onClick={() => setVisible(!visible)}
                    >
                      {visible ? "Ocultar" : "Mostrar"}
                    </Button>
                  </div>
                </Field>
                <Button type="submit" className="h-11" disabled={sending}>
                  {sending && <Spinner aria-hidden />}
                  Entrar
                </Button>
              </FieldGroup>
            </form>
          </div>
        </div>
        <p className="text-sm text-muted-foreground">
          Demostración con comercios y productos inventados.
        </p>
      </main>
    </div>
  )
}
