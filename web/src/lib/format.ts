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

const monthDay = new Intl.DateTimeFormat("es-PY", {
  day: "numeric",
  month: "long",
  timeZone: "America/Asuncion",
})

/** Write a moment as "25 de diciembre", in Paraguay's time. */
export function shortDate(moment: string): string {
  return monthDay.format(new Date(moment))
}

const clock = new Intl.DateTimeFormat("es-PY", {
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
  timeZone: "America/Asuncion",
})

/** Write a moment as "25 de diciembre, 14:32", in Paraguay's time. */
export function dateAndTime(moment: string): string {
  return `${shortDate(moment)}, ${clock.format(new Date(moment))}`
}

/** Write "2026-12-29" as "29 de diciembre". Noon is the same day in Paraguay. */
export function shortDay(date: string): string {
  return shortDate(`${date}T12:00:00-03:00`)
}

export function quantity(amount: number, unit: "box" | "unit"): string {
  if (unit === "unit") return `${amount} un.`
  return amount === 1 ? "1 caja" : `${amount} cajas`
}

const usd = new Intl.NumberFormat("es-PY", {
  minimumFractionDigits: 4,
  maximumFractionDigits: 4,
})

/** Write a cost, which is a fraction of a cent, as "USD 0,0034". */
export function dollars(amount: string): string {
  return `USD\u00a0${usd.format(Number(amount))}`
}
