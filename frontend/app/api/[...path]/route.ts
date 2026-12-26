import { NextRequest, NextResponse } from "next/server";
import { callBackend } from "@/lib/backend";
import { SESSION_COOKIE, SESSION_COOKIE_OPTIONS } from "@/lib/session";

const ISSUES_SESSION = new Set(["auth/signup", "auth/login"]);
const FORWARDED = [
  /^auth\/(signup|login|logout)$/,
  /^profile$/,
  /^tokens\/(mcp|stream)$/,
  /^cart(\/items\/\w+)?$/,
  /^orders(\/preview|\/\w+\/cancel)?$/,
];

/**
 * Forwards browser requests to the backend. The session token stays in an
 * httpOnly cookie, so scripts on the page can never read it.
 */
async function forward(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  const path = pathname.replace("/api/", "");
  if (!FORWARDED.some((allowed) => allowed.test(path)))
    return failure(404, "NOT_FOUND", "There is nothing here.");
  if (request.method !== "GET" && !isSameSite(request)) {
    return failure(403, "WRONG_ORIGIN", "This request came from another site.");
  }

  const token = request.cookies.get(SESSION_COOKIE)?.value;
  let upstream: Response;
  try {
    upstream = await callBackend(`${pathname}${search}`, token, {
      method: request.method,
      headers: { "content-type": "application/json" },
      body: request.method === "GET" ? undefined : await request.text(),
    });
  } catch {
    return failure(
      502,
      "BACKEND_UNAVAILABLE",
      "Twiggy can't be reached. Try again in a minute.",
    );
  }

  if (upstream.ok && ISSUES_SESSION.has(path)) {
    const { token: newToken } = await upstream.json();
    const response = new NextResponse(null, { status: 204 });
    response.cookies.set(SESSION_COOKIE, newToken, SESSION_COOKIE_OPTIONS);
    return response;
  }
  const response = new NextResponse(upstream.body, {
    status: upstream.status,
    headers: {
      "content-type":
        upstream.headers.get("content-type") ?? "application/json",
    },
  });
  if (path === "auth/logout" || upstream.status === 401)
    response.cookies.delete(SESSION_COOKIE);
  return response;
}

function isSameSite(request: NextRequest) {
  const origin = request.headers.get("origin");
  return (
    URL.canParse(origin ?? "") &&
    new URL(origin!).host === request.headers.get("host")
  );
}

function failure(status: number, code: string, message: string) {
  return NextResponse.json({ error: { code, message } }, { status });
}

export {
  forward as DELETE,
  forward as GET,
  forward as PATCH,
  forward as POST,
  forward as PUT,
};
