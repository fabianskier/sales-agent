import { useRef, useState, type SubmitEvent } from "react"

import { OrderSlip } from "@/components/order-slip"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Spinner } from "@/components/ui/spinner"
import { type Line, logIn, type Me } from "@/lib/api"

const REJECTED = {
  title: "Usuario o contraseña incorrectos",
  text: "Después de 5 intentos fallidos hay que esperar 15 minutos.",
}
const OFFLINE = {
  title: "No pudimos conectarnos",
  text: "Probá de nuevo en un momento.",
}

const EXAMPLE: Line[] = [
  {
    code: "LIM-002",
    name: "Lavandina Brisol 5 L",
    quantity: 2,
    unit: "box",
    units_per_box: 4,
    price: 128_000,
    total: 256_000,
  },
  {
    code: "LIM-003",
    name: "Jabón en polvo Brisol 800 g",
    quantity: 10,
    unit: "unit",
    units_per_box: 25,
    price: 14_000,
    total: 140_000,
  },
]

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
    <div className="grid min-h-svh lg:place-items-center lg:p-8">
      <div className="grid w-full bg-card max-lg:content-start lg:max-w-5xl lg:grid-cols-[2fr_3fr] lg:rounded-2xl lg:border lg:shadow-xl lg:shadow-black/5">
        <main className="flex flex-col justify-center px-6 py-10 sm:px-10">
          <div className="mx-auto w-full max-w-sm">
            <h1 className="text-2xl font-semibold">Pedidos mayoristas</h1>
            <p className="mt-1 text-muted-foreground">
              Entrá con el usuario de tu comercio.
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
        </main>

        <aside className="border-t px-6 py-10 sm:px-10 lg:border-t-0 lg:border-l">
          <figure className="mx-auto flex max-w-lg flex-col gap-3">
            <figcaption className="mb-3 text-sm text-muted-foreground">
              Así se arma un pedido. Ejemplo con datos inventados.
            </figcaption>
            <p className="ml-auto max-w-[85%] rounded-xl bg-primary px-4 py-3 text-primary-foreground">
              Mandame 2 cajas de lavandina de 5 litros y 10 jabones en polvo
            </p>
            <p className="mr-auto max-w-[85%] rounded-xl bg-muted px-4 py-3">
              Hay stock de todo. Te preparé el pedido, revisalo antes de
              confirmar:
            </p>
            <OrderSlip lines={EXAMPLE} total={396_000}>
              <p className="mt-3 text-sm text-slip-muted">
                No se descuenta stock hasta que confirmes.
              </p>
            </OrderSlip>
          </figure>
        </aside>
      </div>
    </div>
  )
}
