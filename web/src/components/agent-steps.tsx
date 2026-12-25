import { Circle, Square } from "lucide-react"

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
  search_products: "Busca productos y stock",
  get_draft: "Lee la nota",
  set_draft_line: "Cambia la nota y calcula el total",
  get_delivery_dates: "Mira los días de entrega",
  set_delivery_date: "Cambia el día de entrega",
  list_orders: "Busca pedidos anteriores",
}

/** What happened before an answer. A hollow circle is the model, a square is our code. */
export function AgentSteps({ steps }: { steps: Step[] }) {
  return (
    <Trace className="gap-3">
      <TraceLine>
        <TraceIcon>
          <Circle className="size-3" />
        </TraceIcon>
        <TraceTitle>Modelo: entiende el mensaje</TraceTitle>
      </TraceLine>
      {steps.map((step, index) => (
        <TraceCollapsible key={index}>
          <TraceCollapsibleTrigger>
            <TraceLine status={step.is_error ? "error" : undefined}>
              <TraceIcon>
                <Square className="size-3 fill-current" />
              </TraceIcon>
              <TraceTitle>
                Código: {TITLES[step.tool] ?? step.tool}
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
      <TraceLine>
        <TraceIcon>
          <Circle className="size-3" />
        </TraceIcon>
        <TraceTitle>Modelo: escribe la respuesta</TraceTitle>
      </TraceLine>
    </Trace>
  )
}

function Data({ label, value }: { label: string; value: unknown }) {
  return (
    <div className="py-1">
      <p className="text-sm">{label}</p>
      <pre className="mt-1 max-h-64 overflow-auto rounded-lg bg-muted p-3 font-mono text-xs text-foreground">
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
