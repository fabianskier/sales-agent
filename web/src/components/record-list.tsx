import type { ReactNode, Ref } from "react"

import { cn } from "@/lib/utils"

/** The server sends this many at most. */
const MAX_RECORDS = 50

export type Row = {
  id: string | number
  title: string
  details: string[]
  /** On the right: a figure and what it is about. */
  figure: string | null
  note: string | null
}

/** A list to read, newest first: the orders or the conversations. */
export function RecordList({
  title,
  rows,
  empty,
  selected,
  offline,
  heading,
  onOpen,
}: {
  title: string
  rows: Row[] | undefined
  empty: string
  selected: string | number | null
  offline: boolean
  heading: Ref<HTMLHeadingElement>
  onOpen: (id: Row["id"]) => void
}) {
  return (
    <div className="min-h-0 flex-1 overflow-y-auto p-5">
      {offline && <Offline />}
      <h2
        ref={heading}
        tabIndex={-1}
        className="text-xl font-medium outline-none"
      >
        {title}
      </h2>
      <p className="mt-1 text-sm text-muted-foreground">
        {rows?.length === MAX_RECORDS ? `Los últimos ${MAX_RECORDS}. ` : ""}
        La lista se actualiza sola.
      </p>
      {rows?.length === 0 && <p className="mt-8 text-sm">{empty}</p>}
      <ul aria-label={title} className="-mx-3 mt-4">
        {rows?.map((row) => (
          <li key={row.id} className="border-t first:border-t-0">
            <button
              type="button"
              aria-current={row.id === selected || undefined}
              onClick={() => onOpen(row.id)}
              className={cn(
                "my-1 flex w-full items-baseline justify-between gap-4 rounded-xl px-3 py-2.5 text-left text-sm transition-colors outline-none focus-visible:ring-3 focus-visible:ring-ring",
                row.id === selected ? "bg-muted" : "hover:bg-muted/60"
              )}
            >
              <span className="min-w-0">
                <span className="block truncate font-medium">{row.title}</span>
                {row.details.map((detail) => (
                  <Detail key={detail}>{detail}</Detail>
                ))}
              </span>
              <span className="shrink-0 text-right">
                <span className="block font-medium tabular-nums">
                  {row.figure}
                </span>
                <Detail>{row.note}</Detail>
              </span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}

function Detail({ children }: { children: ReactNode }) {
  return <span className="block text-muted-foreground">{children}</span>
}

export function Offline() {
  return (
    <p role="alert" className="mb-4 text-sm text-destructive">
      No pudimos conectarnos. Probamos de nuevo en unos segundos.
    </p>
  )
}
