const format = new Intl.NumberFormat("es-PY")

/** Write guaraníes. The space does not break, so an amount never splits across lines. */
export function guaranies(amount: number): string {
  return `₲\u00a0${format.format(amount)}`
}
