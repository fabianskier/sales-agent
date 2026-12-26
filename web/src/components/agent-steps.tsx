import {
  CalendarCheck,
  CalendarDays,
  ChartColumn,
  History,
  NotebookPen,
  ReceiptText,
  Search,
  Wrench,
} from "lucide-react"
import type { ReactNode } from "react"

import {
  Trace,
  TraceCollapsible,
  TraceCollapsibleContent,
  TraceCollapsibleTrigger,
  TraceIcon,
  TraceLine,
  TraceTitle,
} from "@/components/ui/trace"
import type { Step } from "@/lib/api"

const TITLES: Record<string, string> = {
  search_products: "Buscó productos y stock",
  get_draft: "Leyó la nota",
  set_draft_line: "Cambió la nota y calculó el total",
  get_delivery_dates: "Miró los días de entrega",
  set_delivery_date: "Cambió el día de entrega",
  list_orders: "Buscó pedidos anteriores",
  sum_sales: "Sumó las ventas",
}

const ICONS: Record<string, ReactNode> = {
  search_products: <Search />,
  get_draft: <ReceiptText />,
  set_draft_line: <NotebookPen />,
  get_delivery_dates: <CalendarDays />,
  set_delivery_date: <CalendarCheck />,
  list_orders: <History />,
  sum_sales: <ChartColumn />,
}

/** The tools that the model asked for and our code ran before an answer. Each one opens to show its data. */
export function AgentSteps({ steps }: { steps: Step[] }) {
  return (
    <Trace>
      {steps.map((step, index) => (
        <TraceCollapsible key={index}>
          <TraceCollapsibleTrigger className="pointer-coarse:min-h-11">
            <TraceLine status={step.is_error ? "error" : undefined}>
              <TraceIcon>{ICONS[step.tool] ?? <Wrench />}</TraceIcon>
              <TraceTitle>
                {TITLES[step.tool] ?? step.tool}
                {step.is_error && " (no se pudo)"}
              </TraceTitle>
            </TraceLine>
          </TraceCollapsibleTrigger>
          <TraceCollapsibleContent>
            <Data label={`El modelo pidió ${step.tool}`} value={step.input} />
            <Data label="El código respondió" value={parse(step.output)} />
          </TraceCollapsibleContent>
        </TraceCollapsible>
      ))}
    </Trace>
  )
}

function Data({ label, value }: { label: string; value: unknown }) {
  return (
    <div className="py-1">
      <p className="text-sm">{label}</p>
      <pre className="mt-1 max-h-64 overflow-auto rounded-xl bg-muted p-3 font-mono text-xs text-foreground">
        {typeof value === "string" ? value : JSON.stringify(value, null, 2)}
      </pre>
    </div>
  )
}

/** The tools answer with JSON, except when they explain an error. */
function parse(output: string): unknown {
  try {
    return JSON.parse(output)
  } catch {
    return output
  }
}
