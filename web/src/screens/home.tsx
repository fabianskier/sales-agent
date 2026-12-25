import { useCallback, useEffect, useState } from "react"

import { AgentSteps } from "@/components/agent-steps"
import { Catalog } from "@/components/catalog"
import { Composer } from "@/components/composer"
import { DraftPanel } from "@/components/draft-panel"
import { OrderSlip } from "@/components/order-slip"
import { Bubble, BubbleContent } from "@/components/ui/bubble"
import { Button } from "@/components/ui/button"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyTitle,
} from "@/components/ui/empty"
import { Message, MessageContent } from "@/components/ui/message"
import {
  MessageScroller,
  MessageScrollerButton,
  MessageScrollerContent,
  MessageScrollerItem,
  MessageScrollerProvider,
  MessageScrollerViewport,
} from "@/components/ui/message-scroller"
import {
  type Chat,
  type Draft,
  type Entry,
  getChat,
  LoggedOut,
  logOut,
  type Me,
  sendMessage,
  startAgain,
} from "@/lib/api"
import { longDate } from "@/lib/format"

const EXAMPLES = [
  "Mandame 2 cajas de lavandina de 5 litros",
  "¿Qué focos tenés?",
  "¿Qué día me pueden entregar?",
]

export function Home({ me, onLogout }: { me: Me; onLogout: () => void }) {
  const [problem, setProblem] = useState<string | null>(null)
  const [chat, setChat] = useState<Chat | null>(null)
  const [text, setText] = useState("")
  const [sending, setSending] = useState<string | null>(null)
  const [stockVersion, setStockVersion] = useState(0)

  const onError = useCallback(
    (error: unknown) => {
      if (error instanceof LoggedOut) onLogout()
      else setProblem("No pudimos conectarnos. Probá de nuevo en un momento.")
    },
    [onLogout]
  )

  useEffect(() => {
    if (me.role !== "admin") getChat().then(setChat, onError)
  }, [me.role, onError])

  async function leave() {
    try {
      await logOut()
      onLogout()
    } catch {
      setProblem("No pudimos cerrar la sesión. Probá de nuevo.")
    }
  }

  async function send() {
    const message = text.trim()
    setText("")
    setSending(message)
    setProblem(null)
    try {
      setChat(await sendMessage(message))
    } catch (error) {
      setText(message)
      if (error instanceof LoggedOut) {
        onLogout()
        return
      }
      setProblem(
        "El asistente no respondió. Tu mensaje sigue escrito: probá de nuevo."
      )
      // The agent may have changed the draft before it failed.
      getChat().then(setChat, onError)
    }
    setSending(null)
  }

  const changeDraft = (draft: Draft) =>
    setChat((now) => now && { ...now, draft })

  return (
    <div className="flex h-svh flex-col bg-card">
      <header className="flex items-center justify-between gap-4 border-b py-2 pr-3 pl-6">
        <h1 className="text-lg font-semibold">Pedidos mayoristas</h1>
        <div className="flex items-center">
          <p className="mr-3 text-sm text-muted-foreground max-md:hidden">
            {me.shop ? `${me.name}, ${me.shop}` : me.name}
          </p>
          {chat !== null && chat.entries.length > 0 && (
            <Button
              variant="ghost"
              className="h-11 px-3"
              disabled={sending !== null}
              onClick={() => startAgain().then(setChat, onError)}
            >
              Nueva charla
            </Button>
          )}
          <Button variant="ghost" className="h-11 px-3" onClick={leave}>
            Salir
          </Button>
        </div>
      </header>
      {problem && (
        <p
          role="alert"
          className="flex items-center justify-between gap-4 border-b px-6 py-1 text-destructive"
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
      {me.role === "admin" && (
        <p className="p-6">
          La cuenta de administración no hace pedidos. Entrá con el usuario de
          un comercio.
        </p>
      )}
      {chat && (
        <main className="grid min-h-0 flex-1 grid-cols-[minmax(0,1fr)] lg:grid-cols-[minmax(0,1fr)_26rem]">
          <section
            aria-label="Charla"
            className="mx-auto flex min-h-0 w-full max-w-3xl flex-col"
          >
            <Thread
              chat={chat}
              sending={sending}
              onExample={setText}
              slip={
                chat.draft.lines.length > 0 && (
                  <DraftPanel
                    draft={chat.draft}
                    disabled={sending !== null}
                    onChange={changeDraft}
                    onOrder={(order, draft) =>
                      setChat({
                        ...chat,
                        draft,
                        entries: [
                          ...chat.entries,
                          { kind: "order", text: "", steps: [], order },
                        ],
                      })
                    }
                    onAnswer={() => setStockVersion((version) => version + 1)}
                    onError={onError}
                  />
                )
              }
            />
            <div className="px-4 pt-2 pb-4 sm:px-6">
              {chat.is_paused ? (
                <p role="status" className="rounded-xl bg-muted px-4 py-3">
                  El asistente está en pausa. Mientras tanto podés armar la nota
                  desde el catálogo.
                </p>
              ) : chat.is_full ? (
                <p role="status" className="rounded-xl bg-muted px-4 py-3">
                  Esta charla llegó a su límite. Apretá Nueva charla para
                  seguir: tu nota no se pierde.
                </p>
              ) : (
                <Composer
                  text={text}
                  busy={sending !== null}
                  onText={setText}
                  onSend={send}
                />
              )}
            </div>
          </section>
          {chat.is_paused ? (
            <aside className="min-h-0 overflow-y-auto border-l px-6 py-6 max-lg:border-t max-lg:border-l-0">
              <Catalog
                draft={chat.draft}
                stockVersion={stockVersion}
                onChange={changeDraft}
                onError={onError}
              />
            </aside>
          ) : (
            <StepsPanel entries={chat.entries} sending={sending !== null} />
          )}
        </main>
      )}
    </div>
  )
}

function Thread({
  chat,
  sending,
  slip,
  onExample,
}: {
  chat: Chat
  sending: string | null
  slip: React.ReactNode
  onExample: (text: string) => void
}) {
  if (chat.entries.length === 0 && sending === null) {
    return (
      <div className="min-h-0 flex-1 overflow-y-auto px-4 pt-6 sm:px-6">
        {/* A draft from an earlier conversation is still there to confirm. */}
        {slip}
        <Empty className={slip ? "py-8" : "h-full"}>
          <EmptyHeader>
            <EmptyTitle className="text-xl">¿Qué necesitás pedir?</EmptyTitle>
            <EmptyDescription className="text-base">
              Escribilo como se lo dirías a tu vendedor. Te armo la nota y vos
              la confirmás.
            </EmptyDescription>
          </EmptyHeader>
          {!chat.is_paused && (
            <EmptyContent>
              {EXAMPLES.map((example) => (
                <Button
                  key={example}
                  variant="outline"
                  className="h-11 px-4"
                  onClick={() => onExample(example)}
                >
                  {example}
                </Button>
              ))}
            </EmptyContent>
          )}
        </Empty>
      </div>
    )
  }

  return (
    <MessageScrollerProvider autoScroll>
      <MessageScroller className="min-h-0 flex-1">
        <MessageScrollerViewport aria-label="Mensajes">
          <MessageScrollerContent
            aria-busy={sending !== null}
            className="gap-4 px-4 py-6 sm:px-6"
          >
            {chat.entries.map((entry, index) => (
              <MessageScrollerItem
                key={index}
                messageId={String(index)}
                scrollAnchor={entry.kind === "customer"}
              >
                <EntryView entry={entry} />
              </MessageScrollerItem>
            ))}
            {sending !== null && (
              <>
                <MessageScrollerItem messageId="sending" scrollAnchor>
                  <CustomerMessage text={sending} />
                </MessageScrollerItem>
                <MessageScrollerItem messageId="thinking">
                  <p role="status" className="shimmer text-muted-foreground">
                    Preparando la respuesta…
                  </p>
                </MessageScrollerItem>
              </>
            )}
            {slip && (
              <MessageScrollerItem messageId="slip">{slip}</MessageScrollerItem>
            )}
          </MessageScrollerContent>
        </MessageScrollerViewport>
        <MessageScrollerButton aria-label="Ir al final" />
      </MessageScroller>
    </MessageScrollerProvider>
  )
}

function CustomerMessage({ text }: { text: string }) {
  return (
    <Message align="end">
      <MessageContent>
        <Bubble align="end">
          <BubbleContent className="text-base whitespace-pre-wrap">
            {text}
          </BubbleContent>
        </Bubble>
      </MessageContent>
    </Message>
  )
}

function EntryView({ entry }: { entry: Entry }) {
  if (entry.order) {
    return (
      <OrderSlip
        lines={entry.order.lines}
        total={entry.order.total}
        orderNumber={entry.order.number}
      >
        <p role="status" className="mt-3">
          Pedido confirmado. Llega el {longDate(entry.order.delivery_date)}.
        </p>
      </OrderSlip>
    )
  }
  if (entry.kind === "customer") return <CustomerMessage text={entry.text} />
  return (
    <Message>
      <MessageContent>
        <Bubble variant="muted">
          <BubbleContent className="text-base whitespace-pre-wrap">
            {entry.text}
          </BubbleContent>
        </Bubble>
        {entry.steps.length > 0 && (
          <details className="px-1 text-sm lg:hidden">
            <summary className="flex min-h-11 cursor-pointer items-center text-muted-foreground">
              Ver los pasos del agente
            </summary>
            <AgentSteps steps={entry.steps} />
          </details>
        )}
      </MessageContent>
    </Message>
  )
}

function StepsPanel({
  entries,
  sending,
}: {
  entries: Entry[]
  sending: boolean
}) {
  const last = entries.findLast((entry) => entry.kind === "agent")

  return (
    <aside
      aria-labelledby="steps"
      className="min-h-0 overflow-y-auto border-l px-6 py-6 max-lg:hidden"
    >
      <h2 id="steps" className="font-medium">
        Pasos del agente
      </h2>
      <p className="mt-1 mb-5 text-sm text-muted-foreground">
        {last
          ? "Lo que pasó antes de la última respuesta. Tocá un paso para ver los datos."
          : "Acá vas a ver qué hizo el modelo y qué hizo el código."}
      </p>
      {last && !sending && (
        <AgentSteps key={entries.length} steps={last.steps} />
      )}
    </aside>
  )
}
