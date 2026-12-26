import { LoaderCircle, MessageCircleDashed, RotateCw } from "lucide-react"
import { type ReactNode, useCallback, useEffect, useState } from "react"

import { AgentSteps } from "@/components/agent-steps"
import { Catalog } from "@/components/catalog"
import { Composer } from "@/components/composer"
import { DraftPanel } from "@/components/draft-panel"
import { OrderSlip } from "@/components/order-slip"
import { Bubble, BubbleContent } from "@/components/ui/bubble"
import { Button } from "@/components/ui/button"
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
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
  useMessageScroller,
} from "@/components/ui/message-scroller"
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip"
import { TraceIcon, TraceLine, TraceTitle } from "@/components/ui/trace"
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
import { cn } from "@/lib/utils"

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

  const isEmpty = chat?.entries.length === 0 && sending === null

  return (
    <div className="flex h-svh flex-col">
      <header className="flex items-center justify-between px-4 pt-2 text-sm sm:px-6">
        <p className="text-muted-foreground">
          {me.shop ? `${me.name}, ${me.shop}` : me.name}
        </p>
        <Button variant="ghost" className="h-11 px-3" onClick={leave}>
          Salir
        </Button>
      </header>
      {/* On a small screen, the paused chat and the catalog are one page that scrolls as a whole. */}
      <main
        className={cn(
          "mx-auto flex min-h-0 w-full flex-1 justify-center gap-4 p-2 max-lg:flex-col sm:p-4 sm:pt-2",
          chat?.is_paused && "max-lg:justify-start max-lg:overflow-y-auto"
        )}
      >
        <section
          className={cn(
            "flex min-h-0 w-full max-w-2xl flex-1 flex-col rounded-3xl border max-lg:mx-auto",
            chat?.is_paused && "max-lg:flex-none"
          )}
        >
          <div className="flex items-start justify-between gap-4 p-5 pb-4 sm:p-8 sm:pb-4">
            <div className="flex flex-col gap-1">
              <h1 className="font-medium">Pedidos mayoristas</h1>
              {!chat?.is_paused && (
                <p className="text-sm text-muted-foreground">
                  Armá el pedido por chat y confirmá la nota
                </p>
              )}
            </div>
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    variant="outline"
                    size="icon"
                    className="rounded-full pointer-coarse:size-11"
                    aria-label="Nueva charla"
                    disabled={sending !== null || !chat || isEmpty}
                    onClick={() => startAgain().then(setChat, onError)}
                  >
                    <RotateCw aria-hidden />
                  </Button>
                </TooltipTrigger>
                <TooltipContent>Nueva charla</TooltipContent>
              </Tooltip>
            </TooltipProvider>
          </div>

          <div className="min-h-0 flex-1">
            {me.role === "admin" && (
              <p className="px-5 sm:px-8">
                La cuenta de administración no hace pedidos. Entrá con el
                usuario de un comercio.
              </p>
            )}
            {chat && (
              <Thread
                chat={chat}
                sending={sending}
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
            )}
          </div>

          <div className="flex flex-col gap-3 p-5 pt-3 sm:p-8 sm:pt-3">
            {problem && (
              <p role="alert" className="text-sm text-destructive">
                {problem}
              </p>
            )}
            {chat?.is_paused && (
              <p
                role="status"
                className="rounded-2xl bg-muted px-4 py-3 text-sm"
              >
                El asistente está en pausa. Mientras tanto podés armar la nota
                desde el catálogo.
              </p>
            )}
            {chat && !chat.is_paused && chat.is_full && (
              <p
                role="status"
                className="rounded-2xl bg-muted px-4 py-3 text-sm"
              >
                Esta charla llegó a su límite. Empezá una nueva con el botón de
                arriba: tu nota no se pierde.
              </p>
            )}
            {chat && !chat.is_paused && !chat.is_full && (
              <>
                {isEmpty && (
                  <div className="flex flex-wrap gap-2">
                    {EXAMPLES.map((example) => (
                      <Button
                        key={example}
                        variant="outline"
                        size="sm"
                        className="pointer-coarse:h-11"
                        onClick={() => setText(example)}
                      >
                        {example}
                      </Button>
                    ))}
                  </div>
                )}
                <Composer
                  text={text}
                  busy={sending !== null}
                  onText={setText}
                  onSend={send}
                />
              </>
            )}
          </div>
        </section>

        {chat?.is_paused && (
          <aside className="min-h-0 w-full max-w-2xl flex-1 rounded-3xl border p-5 max-lg:mx-auto max-lg:flex-none sm:p-8 lg:overflow-y-auto">
            <Catalog
              draft={chat.draft}
              stockVersion={stockVersion}
              onChange={changeDraft}
              onError={onError}
            />
          </aside>
        )}
      </main>
    </div>
  )
}

function Thread({
  chat,
  sending,
  slip,
}: {
  chat: Chat
  sending: string | null
  slip: ReactNode
}) {
  // A draft from an earlier conversation is still there to confirm, so then the thread is not empty.
  if (chat.entries.length === 0 && sending === null && !slip) {
    return (
      <Empty className="h-full">
        <EmptyHeader>
          <EmptyMedia variant="icon">
            <MessageCircleDashed />
          </EmptyMedia>
          <EmptyTitle>
            {chat.is_paused ? "Tu nota está vacía" : "¿Qué necesitás pedir?"}
          </EmptyTitle>
          <EmptyDescription>
            {chat.is_paused
              ? "Los productos que agregues van a aparecer acá."
              : "Escribilo como se lo dirías a tu vendedor. El asistente arma la nota y vos la confirmás."}
          </EmptyDescription>
        </EmptyHeader>
      </Empty>
    )
  }

  return (
    <MessageScrollerProvider autoScroll>
      {slip && sending === null && <ShowSlip version={chat.draft.version} />}
      <MessageScroller>
        <MessageScrollerViewport aria-label="Mensajes">
          <MessageScrollerContent
            aria-busy={sending !== null}
            className="gap-6 px-5 py-2 sm:px-8"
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
                  <div role="status">
                    <TraceLine status="running">
                      <TraceIcon>
                        <LoaderCircle className="animate-spin" />
                      </TraceIcon>
                      <TraceTitle>Pensando</TraceTitle>
                    </TraceLine>
                  </div>
                </MessageScrollerItem>
              </>
            )}
            {slip && (
              <MessageScrollerItem messageId="slip">
                {chat.entries.length === 0 && sending === null && (
                  <p className="mb-4 text-sm">Tenés una nota sin confirmar:</p>
                )}
                {slip}
              </MessageScrollerItem>
            )}
          </MessageScrollerContent>
        </MessageScrollerViewport>
        <MessageScrollerButton aria-label="Ir al final" />
      </MessageScroller>
    </MessageScrollerProvider>
  )
}

/** The scroller keeps the last question at the top, which can leave Confirm out of sight. So when the draft changes, go
 * down to the slip. After any other answer, the question stays where it was. */
function ShowSlip({ version }: { version: number }) {
  const { scrollToMessage } = useMessageScroller()
  useEffect(() => {
    // After the scroller has placed the new messages.
    const timer = setTimeout(
      () => scrollToMessage("slip", { align: "end", scrollMargin: 8 }),
      100
    )
    return () => clearTimeout(timer)
  }, [version, scrollToMessage])
  return null
}

function CustomerMessage({ text }: { text: string }) {
  return (
    <Message align="end">
      <MessageContent>
        <Bubble align="end" variant="muted">
          <BubbleContent className="whitespace-pre-wrap">{text}</BubbleContent>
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
      <MessageContent className="gap-3">
        {entry.steps.length > 0 && <AgentSteps steps={entry.steps} />}
        <p className="text-sm leading-relaxed whitespace-pre-wrap">
          {entry.text}
        </p>
      </MessageContent>
    </Message>
  )
}
