import { NextRequest, NextResponse } from "next/server";
import { callBackend } from "@/lib/backend";
import {
  MEMBER_COOKIE,
  SESSION_COOKIE,
  SESSION_COOKIE_OPTIONS,
} from "@/lib/session";

const ISSUES_TOKEN = /^(auth\/(signup|login)|groups\/[\w-]+\/members)$/;
const FOR_GROUP_MEMBERS = /^groups\/(?!mine$)[\w-]+/;
const FORWARDED = [
  /^auth\/(signup|login|logout)$/,
  /^(profile(\/location)?|suggestions|cities|places)$/,
  /^addresses(\/[\w-]+)?$/,
  /^tokens\/(mcp|stream)$/,
  /^cart(\/items\/\w+)?$/,
  /^groups(\/mine|\/[\w-]+(\/(members|table|menu|items\/\w+))?)?$/,
  /^orders(\/preview|\/\w+\/(cancel|tracking|reorder))?$/,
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

  const cookie = FOR_GROUP_MEMBERS.test(path) ? MEMBER_COOKIE : SESSION_COOKIE;
  const token = request.cookies.get(cookie)?.value;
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

  if (upstream.ok && request.method === "POST" && ISSUES_TOKEN.test(path)) {
    const { token: newToken } = await upstream.json();
    const response = new NextResponse(null, { status: 204 });
    response.cookies.set(cookie, newToken, SESSION_COOKIE_OPTIONS);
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
    response.cookies.delete(cookie);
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
