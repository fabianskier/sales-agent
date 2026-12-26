import {
  ClipboardList,
  type LucideIcon,
  MessagesSquare,
  Plus,
} from "lucide-react"

import { Button } from "@/components/ui/button"
import type { Me, Summary } from "@/lib/api"
import { shortDate } from "@/lib/format"
import { cn } from "@/lib/utils"

/** What the screen shows: the person's own chat, the orders or, for the admin, everyone's chats. */
export type Section = "chat" | "orders" | "all-chats"

/** The current conversation, the previous ones and the account. */
export function ConversationList({
  me,
  current,
  previous,
  selected,
  canStart,
  section,
  onSection,
  onSelect,
  onStart,
  onLeave,
}: {
  me: Me
  /** What the customer wrote first, or null if the conversation is new. */
  current: string | null
  previous: Summary[]
  /** The previous conversation on the screen, or null for the current one. */
  selected: string | null
  canStart: boolean
  section: Section
  onSection: (section: Section) => void
  onSelect: (id: string | null) => void
  onStart: () => void
  onLeave: () => void
}) {
  return (
    <div className="flex h-full min-h-0 flex-col">
      {me.role !== "admin" && (
        <>
          <Button
            variant="outline"
            className="mx-3 h-10 pointer-coarse:h-11"
            disabled={!canStart}
            onClick={onStart}
          >
            <Plus aria-hidden />
            Nueva charla
          </Button>
          <nav
            aria-label="Charlas"
            className="mt-4 min-h-0 flex-1 overflow-y-auto px-3 pb-4"
          >
            <Item
              title={current ?? "Charla nueva"}
              detail="Actual"
              selected={section === "chat" && selected === null}
              onClick={() => onSelect(null)}
            />
            {previous.length > 0 && (
              <h2 className="px-3 pt-6 pb-2 text-sm text-muted-foreground">
                Anteriores
              </h2>
            )}
            <ul className="flex flex-col gap-0.5">
              {previous.map(({ id, title, updated_at, order_number }) => (
                <li key={id}>
                  <Item
                    title={title || "Pedido desde el catálogo"}
                    detail={
                      order_number
                        ? `${shortDate(updated_at)}, pedido N.º ${order_number}`
                        : shortDate(updated_at)
                    }
                    selected={section === "chat" && selected === id}
                    onClick={() => onSelect(id)}
                  />
                </li>
              ))}
            </ul>
          </nav>
        </>
      )}
      {me.role !== "buyer" && (
        <nav
          aria-label="Secciones"
          className={cn("px-3 py-2", me.role !== "admin" && "border-t")}
        >
          <SectionButton
            icon={ClipboardList}
            title={
              me.shop === null ? "Todos los pedidos" : "Pedidos del comercio"
            }
            selected={section === "orders"}
            onClick={() => onSection("orders")}
          />
          {me.role === "admin" && (
            <SectionButton
              icon={MessagesSquare}
              title="Charlas"
              selected={section === "all-chats"}
              onClick={() => onSection("all-chats")}
            />
          )}
        </nav>
      )}
      <div className="mt-auto flex items-center justify-between gap-2 border-t py-3 pr-3 pl-6 text-sm">
        <p className="min-w-0">
          <span className="block truncate font-medium">{me.name}</span>
          {me.shop && (
            <span className="block truncate text-muted-foreground">
              {me.shop}
            </span>
          )}
        </p>
        <Button variant="ghost" className="h-11 px-3" onClick={onLeave}>
          Salir
        </Button>
      </div>
    </div>
  )
}

function Item({
  title,
  detail,
  selected,
  onClick,
}: {
  title: string
  detail: string
  selected: boolean
  onClick: () => void
}) {
  return (
    <button
      type="button"
      aria-current={selected || undefined}
      onClick={onClick}
      className={cn(
        "w-full rounded-xl px-3 py-2 text-left text-sm transition-colors outline-none focus-visible:ring-3 focus-visible:ring-ring/50",
        selected ? "bg-muted" : "hover:bg-muted/60"
      )}
    >
      <span className="block truncate">{title}</span>
      <span className="block truncate text-muted-foreground">{detail}</span>
    </button>
  )
}

function SectionButton({
  icon: Icon,
  title,
  selected,
  onClick,
}: {
  icon: LucideIcon
  title: string
  selected: boolean
  onClick: () => void
}) {
  return (
    <button
      type="button"
      aria-current={selected || undefined}
      onClick={onClick}
      className={cn(
        "flex h-11 w-full items-center gap-2 rounded-xl px-3 text-left text-sm transition-colors outline-none focus-visible:ring-3 focus-visible:ring-ring",
        selected ? "bg-muted" : "hover:bg-muted/60"
      )}
    >
      <Icon aria-hidden className="size-4" />
      {title}
    </button>
  )
}
