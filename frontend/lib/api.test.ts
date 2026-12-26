import { expect, test, vi } from "vitest";
import { api, ApiError } from "./api";

function respond(response: Response) {
  const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(response);
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

test("sends and reads JSON", async () => {
  const fetchMock = respond(Response.json({ active: true }));
  expect(await api("tokens/mcp", { method: "PUT", body: { a: 1 } })).toEqual({
    active: true,
  });
  const [url, init] = fetchMock.mock.calls[0];
  expect(url).toBe("/api/tokens/mcp");
  expect(init?.body).toBe('{"a":1}');
});

test("accepts an empty reply", async () => {
  respond(new Response(null, { status: 204 }));
  expect(await api("tokens/mcp", { method: "DELETE" })).toBeUndefined();
});

test("shows the backend's own message", async () => {
  respond(
    Response.json(
      { error: { code: "EMAIL_TAKEN", message: "Already used" } },
      { status: 409 },
    ),
  );
  await expect(api("auth/signup")).rejects.toEqual(
    new ApiError("EMAIL_TAKEN", "Already used"),
  );
});

test.each([
  [
    ["body", "city"],
    "Value error, Twiggy delivers in Pune",
    "City: Twiggy delivers in Pune",
  ],
  [
    ["body", "profile", "budget"],
    "Input should be greater than 0",
    "Budget: Input should be greater than 0",
  ],
  [
    ["body"],
    "Value error, That location is not in Pune",
    "That location is not in Pune",
  ],
])("explains an invalid field at %s", async (loc, msg, message) => {
  respond(Response.json({ detail: [{ loc, msg }] }, { status: 422 }));
  await expect(api("profile")).rejects.toMatchObject({
    code: "INVALID_INPUT",
    message,
  });
});

test("a reply that is not JSON still gives a readable error", async () => {
  respond(new Response("<html>Bad gateway</html>", { status: 502 }));
  await expect(api("profile")).rejects.toMatchObject({ code: "UNKNOWN" });
});
