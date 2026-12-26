import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { callBackend } from "./backend";

export const SESSION_COOKIE = "twiggy_session";
/** Identifies a friend who joined a group order, who may have no account. */
export const MEMBER_COOKIE = "twiggy_member";
export const SESSION_COOKIE_OPTIONS = {
  httpOnly: true,
  secure: process.env.NODE_ENV === "production",
  sameSite: "lax",
  path: "/",
  maxAge: 7 * 24 * 60 * 60,
} as const;

/** Reads from the backend as the signed-in user, or sends the visitor to log in. */
export async function readAsUser<T>(path: string): Promise<T> {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  if (!token) redirect("/login");
  const response = await callBackend(path, token);
  if (response.status === 401) redirect("/login");
  if (!response.ok)
    throw new Error(`Reading ${path} failed with status ${response.status}`);
  return response.json();
}
