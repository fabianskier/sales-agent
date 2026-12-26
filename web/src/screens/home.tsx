import { Menu } from "lucide-react"
import { useCallback, useEffect, useRef, useState } from "react"

import { Brand } from "@/components/brand"
import { Catalog } from "@/components/catalog"
import { Composer } from "@/components/composer"
import { ConversationList, type Section } from "@/components/conversation-list"
import { DraftPanel } from "@/components/draft-panel"
import { ConfirmedSlip } from "@/components/order-slip"
import { Thread } from "@/components/thread"
import { Button } from "@/components/ui/button"
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet"
import {
  type Chat,
  type Draft,
  type Entry,
  getChat,
  getPrevious,
  LoggedOut,
  logOut,
  type Me,
  sendMessage,
  startAgain,
} from "@/lib/api"
import { useMedia } from "@/lib/use-media"
import { cn } from "@/lib/utils"
import { AllChats } from "@/screens/all-chats"
import { Orders } from "@/screens/orders"

/** What the chat says to someone from a shop, who orders, and to the distributor, who only asks. */
const SHOP = {
  empty: {
    title: "¿Qué necesitás pedir?",
    text: "Escribilo como se lo dirías a tu vendedor. El asistente arma la nota y vos la confirmás.",
  },
  placeholder: "Escribí tu pedido",
  examples: [
    "Mandame 2 cajas de lavandina de 5 litros",
    "¿Qué focos tenés?",
    "¿Qué día me pueden entregar?",
  ],
}
const DISTRIBUTOR = {
  empty: {
    title: "¿Qué querés saber?",
    text: "Preguntá por las ventas, los pedidos o el stock. El asistente solo consulta: no cambia nada.",
  },
  placeholder: "Escribí tu consulta",
  examples: [
    "¿Cuánto vendimos en los últimos 7 días?",
    "¿Qué comercio compra más?",
    "¿Qué pidió Diana la última vez?",
  ],
}

export function Home({ me, onLogout }: { me: Me; onLogout: () => void }) {
  const [problem, setProblem] = useState<string | null>(null)
  const [chat, setChat] = useState<Chat | null>(null)
  const [text, setText] = useState("")
  const [sending, setSending] = useState<string | null>(null)
  const [stockVersion, setStockVersion] = useState(0)
  // The previous conversation on the screen. They never change, so each one is read once.
  const [selected, setSelected] = useState<string | null>(null)
  const [previous, setPrevious] = useState<Record<string, Entry[]>>({})
  const [listOpen, setListOpen] = useState(false)
  const [newOrder, setNewOrder] = useState<number>()
  // Without a shop there is nothing to order: they start with the orders of everyone.
  const isShop = me.shop !== null
  const canChat = me.role !== "admin"
  const words = isShop ? SHOP : DISTRIBUTOR
  const [section, setSection] = useState<Section>(isShop ? "chat" : "orders")
  const composer = useRef<HTMLTextAreaElement>(null)
  const isWide = useMedia("(min-width: 1100px)")

  const onError = useCallback(
    (error: unknown) => {
      if (error instanceof LoggedOut) onLogout()
      else setProblem("No pudimos conectarnos. Probá de nuevo en un momento.")
    },
    [onLogout]
  )

  useEffect(() => {
    if (canChat) getChat().then(setChat, onError)
  }, [canChat, onError])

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
    setNewOrder(undefined)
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

  function select(id: string | null) {
    setNewOrder(undefined)
    setSection("chat")
    setSelected(id)
    setListOpen(false)
    setProblem(null)
    if (id !== null && !previous[id]) {
      getPrevious(id).then(
        (entries) => setPrevious((now) => ({ ...now, [id]: entries })),
        onError
      )
    }
  }

  function start() {
    setSection("chat")
    setSelected(null)
    setListOpen(false)
    setProblem(null)
    startAgain().then((next) => {
      setChat(next)
      composer.current?.focus()
    }, onError)
  }

  const menu = canChat ? "Charlas" : "Menú"
  const isEmpty = chat?.entries.length === 0 && sending === null
  const lastOrder = chat?.entries.findLast((entry) => entry.order)?.order
  // Next to a previous conversation goes the order that came out of it.
  const pastOrder =
    selected !== null &&
    previous[selected]?.findLast((entry) => entry.order)?.order
  const hasDraft = (chat?.draft?.lines.length ?? 0) > 0

  const list = (
    <ConversationList
      me={me}
      current={sending ?? chat?.entries[0]?.text ?? null}
      previous={chat?.previous ?? []}
      selected={selected}
      canStart={
        chat !== null &&
        sending === null &&
        (!isEmpty || section !== "chat" || selected !== null)
      }
      section={section}
      onSection={(next) => {
        setSection(next)
        setListOpen(false)
      }}
      onSelect={select}
      onStart={start}
      onLeave={leave}
    />
  )

  const slip = chat?.draft && hasDraft && (
    <DraftPanel
      draft={chat.draft}
      disabled={sending !== null}
      fill={isWide}
      onChange={changeDraft}
      onOrder={(order, draft) => {
        setNewOrder(order.number)
        setChat({
          ...chat,
          draft,
          entries: [
            ...chat.entries,
            { kind: "order", text: "", steps: [], order },
          ],
        })
      }}
      onAnswer={() => setStockVersion((version) => version + 1)}
      onError={onError}
    />
  )

  const alert = problem && (
    <p role="alert" className="text-sm text-destructive">
      {problem}
    </p>
  )

  let center = null
  if (selected !== null) {
    center = (
      <>
        <div className="min-h-0 flex-1">
          {previous[selected] && (
            <Thread
              key={selected}
              entries={previous[selected]}
              shownOrder={isWide && pastOrder ? pastOrder.number : undefined}
            />
          )}
        </div>
        <div className="flex flex-col gap-3 p-5">
          {alert}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-muted py-2 pr-2 pl-4 text-sm">
            Esta charla ya terminó
            <Button
              variant="outline"
              className="pointer-coarse:h-11"
              onClick={() => select(null)}
            >
              Volver a la actual
            </Button>
          </div>
        </div>
      </>
    )
  } else if (chat?.is_paused) {
    // One page that scrolls as a whole: on a small screen the slip goes first.
    center = (
      <div className="flex min-h-0 flex-1 flex-col gap-6 overflow-y-auto p-5">
        {alert}
        <p role="status" className="rounded-2xl bg-muted px-4 py-3 text-sm">
          El asistente está en pausa.{" "}
          {isShop
            ? "Mientras tanto podés armar la nota desde el catálogo."
            : "Los pedidos se siguen viendo en Todos los pedidos."}
        </p>
        {!isWide &&
          (slip ||
            (lastOrder && (
              <ConfirmedSlip
                order={lastOrder}
                takesFocus={lastOrder.number === newOrder}
              />
            )))}
        {chat.draft && (
          <Catalog
            draft={chat.draft}
            stockVersion={stockVersion}
            onChange={changeDraft}
            onError={onError}
          />
        )}
      </div>
    )
  } else if (chat) {
    center = (
      <>
        <div className="min-h-0 flex-1">
          <Thread
            entries={chat.entries}
            sending={sending}
            slip={!isWide && slip}
            slipVersion={chat.draft?.version}
            shownOrder={isWide && !hasDraft ? lastOrder?.number : undefined}
            newOrder={newOrder}
            empty={words.empty}
          />
        </div>
        <div className="flex flex-col gap-3 p-5 pt-3 [@media(max-height:480px)]:py-2">
          {alert}
          {chat.is_full ? (
            <div
              role="status"
              className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-muted py-2 pr-2 pl-4 text-sm"
            >
              Esta charla llegó a su límite.{isShop && " Tu nota no se pierde."}
              <Button
                variant="outline"
                className="pointer-coarse:h-11"
                onClick={start}
              >
                Nueva charla
              </Button>
            </div>
          ) : (
            <>
              {isEmpty && (
                <div className="flex flex-wrap gap-2">
                  {words.examples.map((example) => (
                    <Button
                      key={example}
                      variant="outline"
                      size="sm"
                      className="pointer-coarse:h-11"
                      onClick={() => {
                        setText(example)
                        composer.current?.focus()
                      }}
                    >
                      {example}
                    </Button>
                  ))}
                </div>
              )}
              <Composer
                ref={composer}
                placeholder={words.placeholder}
                text={text}
                busy={sending !== null}
                onText={setText}
                onSend={send}
              />
            </>
          )}
        </div>
      </>
    )
  }

  return (
    <div className={cn("flex h-svh", !isWide && "flex-col")}>
      {isWide ? (
        <aside
          aria-label="Menú"
          className="flex w-64 shrink-0 flex-col border-r"
        >
          <h1 className="px-6 py-5 font-semibold">
            <Brand />
          </h1>
          <div className="min-h-0 flex-1">{list}</div>
        </aside>
      ) : (
        <header className="flex items-center gap-2 border-b px-2 py-1.5">
          <Sheet open={listOpen} onOpenChange={setListOpen}>
            <SheetTrigger asChild>
              <Button variant="ghost" className="size-11" aria-label={menu}>
                <Menu aria-hidden />
              </Button>
            </SheetTrigger>
            <SheetContent side="left" showCloseButton={false}>
              <SheetHeader className="px-6 py-5">
                <SheetTitle>{menu}</SheetTitle>
                <SheetDescription className="sr-only">
                  {canChat
                    ? "Tus charlas de los últimos 30 días y tu cuenta"
                    : "Las secciones y tu cuenta"}
                </SheetDescription>
              </SheetHeader>
              <div className="min-h-0 flex-1">{list}</div>
            </SheetContent>
          </Sheet>
          <h1 className="font-semibold">
            <Brand />
          </h1>
        </header>
      )}

      {section === "all-chats" ? (
        <AllChats key="all-chats" isWide={isWide} onLogout={onLogout} />
      ) : section === "orders" ? (
        <Orders me={me} isWide={isWide} onLogout={onLogout} />
      ) : (
        <>
          <main className="mx-auto flex min-h-0 w-full max-w-3xl min-w-0 flex-1 flex-col">
            {center}
          </main>

          {isWide && isShop && chat && (
            <aside
              aria-label="Tu pedido"
              className="w-[clamp(20rem,30vw,27rem)] shrink-0 py-4 pr-4"
            >
              {pastOrder ? (
                <ConfirmedSlip order={pastOrder} fill />
              ) : (
                slip ||
                (lastOrder ? (
                  <ConfirmedSlip
                    order={lastOrder}
                    fill
                    takesFocus={lastOrder.number === newOrder}
                  />
                ) : (
                  <section className="flex h-full flex-col items-center justify-center rounded-3xl border border-dashed p-8 text-center text-sm">
                    <h2 className="font-medium">Tu nota de pedido</h2>
                    <p className="mt-1 text-balance text-muted-foreground">
                      Los productos que pidas van a aparecer acá.
                    </p>
                  </section>
                ))
              )}
            </aside>
          )}
        </>
      )}
    </div>
  )
}
