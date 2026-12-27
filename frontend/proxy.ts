import { type NextRequest, NextResponse } from "next/server";
import { SESSION_COOKIE } from "@/lib/session";

/** Sends visitors without a session to log in. Pages still check that the session is valid. */
export function proxy(request: NextRequest) {
  if (!request.cookies.has(SESSION_COOKIE)) {
    return NextResponse.redirect(new URL("/login", request.url));
  }
}

export const config = {
  matcher: [
    "/chat/:path*",
    "/orders/:path*",
    "/foodie/:path*",
    "/profile/:path*",
  ],
};
