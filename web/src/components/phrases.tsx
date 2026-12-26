import { cn } from "@/lib/utils"

/** How customers write, from the edges to the middle. The one in the middle is what every seller here gets asked. */
const PHRASES = [
  ["¿Tenés focos de luz cálida?", "opacity-45"],
  ["Mandame 2 cajas de lavandina", "opacity-70"],
  ["¿Precio?", ""],
  ["¿Qué día me llega?", "opacity-70"],
  ["Lo mismo que la última vez", "opacity-45"],
] as const

/** Decoration for the login: a phone shows only the form. */
export function Phrases() {
  return (
    <div
      aria-hidden
      className="flex flex-col justify-center gap-5 overflow-hidden border-r bg-card px-12 max-lg:hidden"
    >
      {PHRASES.map(([phrase, faded]) => (
        <p
          key={phrase}
          className={cn(
            "text-[clamp(1.75rem,3vw,3rem)] leading-tight font-medium tracking-tight text-balance",
            faded
          )}
        >
          {phrase}
        </p>
      ))}
    </div>
  )
}
