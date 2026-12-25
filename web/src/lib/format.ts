const format = new Intl.NumberFormat("es-PY")

/** Write guaraníes. The space does not break, so an amount never splits across lines. */
export function guaranies(amount: number): string {
  return `₲\u00a0${format.format(amount)}`
}

const day = new Intl.DateTimeFormat("es-PY", {
  weekday: "long",
  day: "numeric",
  month: "long",
  timeZone: "UTC",
})

/** Write "2026-12-29" as "martes, 29 de diciembre". */
export function longDate(date: string): string {
  return day.format(new Date(`${date}T00:00:00Z`))
}

export function quantity(amount: number, unit: "box" | "unit"): string {
  if (unit === "unit") return `${amount} un.`
  return amount === 1 ? "1 caja" : `${amount} cajas`
}
