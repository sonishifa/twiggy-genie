import { NextRequest } from "next/server";
import { beforeEach, expect, test, vi } from "vitest";
import { DELETE, GET, POST, PUT } from "./route";

const SITE = "https://twiggy.example";
const backend = vi.fn<typeof fetch>();

beforeEach(() => {
  backend.mockReset();
  vi.stubGlobal("fetch", backend);
});

function request(
  method: string,
  path: string,
  headers: HeadersInit = {},
  body?: object,
) {
  return new NextRequest(`${SITE}/api/${path}`, {
    method,
    headers: { host: "twiggy.example", origin: SITE, ...headers },
    body: body && JSON.stringify(body),
  });
}

const signedIn = { cookie: "twiggy_session=secret-token" };

test.each(["auth/login", "auth/signup"])(
  "%s keeps the token in a protected cookie",
  async (path) => {
    backend.mockResolvedValue(Response.json({ token: "secret-token" }));
    const response = await POST(
      request("POST", path, {}, { email: "a@example.com" }),
    );

    expect(await response.text()).not.toContain("secret-token");
    const cookie = response.headers.get("set-cookie");
    expect(cookie).toContain("twiggy_session=secret-token");
    expect(cookie).toMatch(/HttpOnly/i);
    expect(cookie).toMatch(/SameSite=lax/i);
  },
);

test("the cookie becomes a bearer token and is not forwarded", async () => {
  backend.mockResolvedValue(Response.json({ name: "Shifa" }));
  const response = await GET(request("GET", "profile?a=1", signedIn));

  expect(await response.json()).toEqual({ name: "Shifa" });
  const [url, init] = backend.mock.calls[0];
  expect(String(url)).toBe("http://localhost:8000/api/profile?a=1");
  const headers = new Headers(init?.headers);
  expect(headers.get("authorization")).toBe("Bearer secret-token");
  expect(headers.get("cookie")).toBeNull();
});

test.each([
  ["another site", { origin: "https://evil.example" }],
  ["an unknown site", { origin: "null" }],
])("writes from %s are refused", async (_, headers) => {
  const response = await PUT(
    request("PUT", "profile", { ...signedIn, ...headers }, {}),
  );
  expect(response.status).toBe(403);
  expect(backend).not.toHaveBeenCalled();
});

test("writes without an origin are refused", async () => {
  const unlabelled = request("DELETE", "tokens/mcp", signedIn);
  unlabelled.headers.delete("origin");
  expect((await DELETE(unlabelled)).status).toBe(403);
});

test.each([
  "eval/token",
  "auth",
  "profile/extra",
  "auth/login/..%2f..%2fdocs",
  "chat",
  "cart/items/..%2f..",
  "orders/a/b",
])("%s is not forwarded", async (path) => {
  const response = await POST(request("POST", path));
  expect(response.status).toBe(404);
  expect(backend).not.toHaveBeenCalled();
});

test("logging out always removes the cookie", async () => {
  backend.mockResolvedValue(new Response(null, { status: 204 }));
  const response = await POST(request("POST", "auth/logout", signedIn));
  expect(response.status).toBe(204);
  expect(response.headers.get("set-cookie")).toContain("twiggy_session=;");
});

test("an expired session removes the cookie", async () => {
  backend.mockResolvedValue(Response.json({ error: {} }, { status: 401 }));
  const response = await GET(request("GET", "profile", signedIn));
  expect(response.status).toBe(401);
  expect(response.headers.get("set-cookie")).toContain("twiggy_session=;");
});

test("a backend that cannot be reached gives a clear error", async () => {
  backend.mockRejectedValue(new TypeError("fetch failed"));
  const response = await GET(request("GET", "profile", signedIn));
  expect(response.status).toBe(502);
  expect((await response.json()).error.code).toBe("BACKEND_UNAVAILABLE");
});

test("a friend in a group uses a separate cookie from an account", async () => {
  backend.mockResolvedValue(Response.json({ token: "member-token" }));
  const joined = await POST(
    request("POST", "groups/abc-123/members", signedIn, {}),
  );
  expect(joined.headers.get("set-cookie")).toContain(
    "twiggy_member=member-token",
  );

  backend.mockResolvedValue(Response.json({}));
  const both = {
    cookie: "twiggy_session=secret-token; twiggy_member=member-token",
  };
  await GET(request("GET", "groups/abc-123/table", both));
  await GET(request("GET", "groups/mine", both));
  await POST(request("POST", "groups", both));
  const sent = backend.mock.calls
    .slice(1)
    .map(([, init]) => new Headers(init?.headers));
  expect(sent.map((headers) => headers.get("authorization"))).toEqual([
    "Bearer member-token",
    "Bearer secret-token",
    "Bearer secret-token",
  ]);
});
