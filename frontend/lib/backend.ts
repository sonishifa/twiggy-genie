export const BACKEND_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/** Calls Twiggy's backend from the Next.js server. */
export function callBackend(
  path: string,
  token: string | undefined,
  init: RequestInit = {},
) {
  const headers = new Headers(init.headers);
  if (token) headers.set("authorization", `Bearer ${token}`);
  return fetch(new URL(path, BACKEND_URL), {
    ...init,
    headers,
    cache: "no-store",
  });
}
