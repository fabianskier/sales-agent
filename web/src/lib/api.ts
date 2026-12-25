export type Me = {
  username: string
  name: string
  role: "buyer" | "owner" | "admin"
  shop: string | null
}

async function call(path: string, options?: RequestInit): Promise<Response> {
  const response = await fetch(`/api${path}`, options)
  if (!response.ok && response.status !== 401) {
    throw new Error(`${path} answered ${response.status}`)
  }
  return response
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
  const response = await call("/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  })
  return response.ok ? response.json() : null
}

export async function logOut(): Promise<void> {
  await call("/logout", { method: "POST" })
}
