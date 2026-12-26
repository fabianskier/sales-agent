export type Me = {
  username: string
  name: string
  role: "buyer" | "owner" | "distributor" | "admin"
  shop: string | null
}

export type Unit = "box" | "unit"

export type Product = {
  code: string
  name: string
  unit_price: number
  units_per_box: number
  box_price: number
  stock_units: number
  stock_boxes: number
}

export type Line = {
  code: string
  name: string
  quantity: number
  unit: Unit
  units_per_box: number
  price: number
  total: number
}

export type Draft = {
  version: number
  lines: Line[]
  total: number
  delivery_date: string | null
  delivery_options: string[]
}

export type Order = {
  number: number
  lines: Line[]
  total: number
  delivery_date: string
}

/** An order in the list of the owner or the admin. */
export type OrderSummary = {
  number: number
  created_at: string
  shop: string
  buyer: string
  delivery_date: string
  total: number
}

export type Confirmation = {
  draft: Draft
  order: Order | null
  reason: string | null
  shortages: { code: string; requested: number; available: number }[]
}

export type Step = {
  tool: string
  input: Record<string, unknown>
  output: string
  is_error: boolean
}

export type Entry = {
  kind: "customer" | "agent" | "order"
  text: string
  steps: Step[]
  order: Order | null
}

/** A finished conversation in the list of previous ones. */
export type Summary = {
  id: string
  title: string
  updated_at: string
  order_number: number | null
}

/** Anybody's conversation, for the admin. */
export type CustomerSummary = Summary & {
  buyer: string
  /** null for the distributor. */
  shop: string | null
  /** A decimal number, as text. */
  cost_usd: string
}

export type Chat = {
  entries: Entry[]
  /** Only for people from a shop. */
  draft: Draft | null
  is_paused: boolean
  is_full: boolean
  previous: Summary[]
}

/** The session ended: the customer has to log in again. */
export class LoggedOut extends Error {}

/** There are fewer units than the customer asked for. */
export class NotEnoughStock extends Error {
  available: number

  constructor(available: number) {
    super(`only ${available} units available`)
    this.available = available
  }
}

async function call(path: string, options?: RequestInit): Promise<Response> {
  const response = await fetch(`/api${path}`, options)
  if (!response.ok && response.status !== 401) {
    throw new Error(`${path} answered ${response.status}`)
  }
  return response
}

function send(method: string, body: unknown): RequestInit {
  return {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  }
}

/** Call an endpoint that needs a session. */
async function ask<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, options)
  if (response.status === 401) throw new LoggedOut()
  if (response.status === 409) {
    throw new NotEnoughStock((await response.json()).detail.available)
  }
  if (!response.ok) throw new Error(`${path} answered ${response.status}`)
  return response.json()
}

export function getProducts(search: string): Promise<Product[]> {
  return ask(`/products?search=${encodeURIComponent(search)}`)
}

/** The latest orders that this person is allowed to see. */
export function getOrders(): Promise<OrderSummary[]> {
  return ask("/orders")
}

export function getOrder(number: number): Promise<Order> {
  return ask(`/orders/${number}`)
}

export function getAllChats(): Promise<CustomerSummary[]> {
  return ask("/all-chats")
}

export function getAnyChat(id: string): Promise<Entry[]> {
  return ask(`/all-chats/${id}`)
}

export function getChat(): Promise<Chat> {
  return ask("/chat")
}

/** Read a previous conversation. */
export function getPrevious(id: string): Promise<Entry[]> {
  return ask(`/chat/${id}`)
}

/** Send a message and wait for the whole answer. */
export function sendMessage(text: string): Promise<Chat> {
  return ask("/chat", send("POST", { text }))
}

/** Leave this conversation. The draft stays. */
export function startAgain(): Promise<Chat> {
  return ask("/chat", { method: "DELETE" })
}

export function setLine(
  code: string,
  quantity: number,
  unit: Unit
): Promise<Draft> {
  return ask(`/draft/lines/${code}`, send("PUT", { quantity, unit }))
}

export function removeLine(code: string): Promise<Draft> {
  return ask(`/draft/lines/${code}`, { method: "DELETE" })
}

export function setDelivery(date: string): Promise<Draft> {
  return ask("/draft/delivery", send("PUT", { date }))
}

/** Confirm the version on the screen. Trying again never creates a second order. */
export function confirmDraft(version: number): Promise<Confirmation> {
  return ask("/draft/confirm", send("POST", { version }))
}

/** Return who is logged in, or null. */
export async function getMe(): Promise<Me | null> {
  const response = await call("/me")
  return response.ok ? response.json() : null
}

/** Return who logged in, or null if the server did not accept it. It does not say why. */
export async function logIn(
  username: string,
  password: string
): Promise<Me | null> {
  const response = await call("/login", send("POST", { username, password }))
  return response.ok ? response.json() : null
}

export async function logOut(): Promise<void> {
  await call("/logout", { method: "POST" })
}
