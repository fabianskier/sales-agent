import { Check, LoaderCircle, MessageCircleDashed } from "lucide-react"
import { type ReactNode, useEffect } from "react"

import { AgentSteps } from "@/components/agent-steps"
import { ConfirmedSlip } from "@/components/order-slip"
import { Bubble, BubbleContent } from "@/components/ui/bubble"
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
import { TraceIcon, TraceLine, TraceTitle } from "@/components/ui/trace"
import type { Entry } from "@/lib/api"

/** The messages of a conversation. On a small screen the slip goes last. */
export function Thread({
  entries,
  sending = null,
  slip,
  slipVersion = 0,
  shownOrder,
  newOrder,
  empty,
}: {
  entries: Entry[]
  /** The message that waits for its answer. */
  sending?: string | null
  slip?: ReactNode
  slipVersion?: number
  /** The order that is already on the screen as a slip, next to the messages. */
  shownOrder?: number
  /** The order that was just confirmed. */
  newOrder?: number
  /** What to say before the first message. */
  empty?: { title: string; text: string }
}) {
  // A draft from an earlier conversation is still there to confirm, so then the thread is not empty.
  if (entries.length === 0 && sending === null && !slip && empty) {
    return (
      <Empty className="h-full">
        <EmptyHeader>
          <EmptyMedia variant="icon">
            <MessageCircleDashed />
          </EmptyMedia>
          <EmptyTitle>{empty.title}</EmptyTitle>
          <EmptyDescription>{empty.text}</EmptyDescription>
        </EmptyHeader>
      </Empty>
    )
  }

  return (
    <MessageScrollerProvider autoScroll>
      {slip && sending === null && (
        <Show messageId="slip" version={slipVersion} />
      )}
      {entries.at(-1)?.order && (
        <Show messageId={String(entries.length - 1)} version={entries.length} />
      )}
      <MessageScroller>
        <MessageScrollerViewport aria-label="Mensajes">
          <MessageScrollerContent
            aria-busy={sending !== null}
            className="gap-6 px-5 py-2 sm:px-8"
          >
            {entries.map((entry, index) => (
              <MessageScrollerItem
                key={index}
                messageId={String(index)}
                scrollAnchor={entry.kind === "customer"}
              >
                <EntryView
                  entry={entry}
                  isShown={entry.order?.number === shownOrder}
                  isNew={entry.order?.number === newOrder}
                />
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
                {entries.length === 0 && sending === null && (
                  <p className="mb-4 text-sm">Tenés una nota sin confirmar:</p>
                )}
                {slip}
              </MessageScrollerItem>
            )}
          </MessageScrollerContent>
        </MessageScrollerViewport>
        <MessageScrollerButton
          aria-label="Ir al final"
          className="pointer-coarse:size-11"
        />
      </MessageScroller>
    </MessageScrollerProvider>
  )
}

/** The scroller keeps the last question at the top, which can leave Confirm or a new order out of sight. So go down when
 * the draft changes or an order is created. After any other answer, the question stays where it was. */
function Show({ messageId, version }: { messageId: string; version: number }) {
  const { scrollToMessage } = useMessageScroller()
  useEffect(() => {
    // After the scroller has placed the new messages.
    const timer = setTimeout(
      () => scrollToMessage(messageId, { align: "end", scrollMargin: 8 }),
      100
    )
    return () => clearTimeout(timer)
  }, [messageId, version, scrollToMessage])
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

function EntryView({
  entry,
  isShown,
  isNew,
}: {
  entry: Entry
  isShown: boolean
  isNew: boolean
}) {
  if (entry.order && isShown) {
    return (
      <p role="status" className="flex items-center gap-2 text-sm">
        <Check aria-hidden className="size-4 text-muted-foreground" />
        Pedido N.º {entry.order.number} confirmado
      </p>
    )
  }
  if (entry.order) {
    return <ConfirmedSlip order={entry.order} takesFocus={isNew} />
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
