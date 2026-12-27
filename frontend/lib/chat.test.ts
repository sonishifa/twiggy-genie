import { expect, test } from "vitest";
import {
  type ChatEvent,
  chatReducer,
  EMPTY_CART,
  latestReply,
  newChat,
  type Order,
  type Preview,
} from "./chat";

const CART = { ...EMPTY_CART, total: 343 };
const PREVIEW = {
  confirmation_id: "first",
  cart: CART,
  checks: ["Veg"],
} as Preview;
const ORDER = { id: "TW1", total: 343 } as Order;

function after(...events: ChatEvent[]) {
  const asked = chatReducer(newChat(), { type: "sent", text: "a dosa" });
  return chatReducer(asked, { type: "received", events });
}

const token = (text: string): ChatEvent => ({ type: "token", data: { text } });

test("streamed text joins into one reply", () => {
  const { entries } = after(token("One "), token("dosa"));
  expect(entries).toEqual([
    { kind: "user", text: "a dosa" },
    { kind: "genie", text: "One dosa" },
  ]);
});

test("a tool call is one entry that fills in when it ends", () => {
  const started: ChatEvent = {
    type: "tool_start",
    data: { name: "view_cart", arguments: {} },
  };
  const ended: ChatEvent = {
    type: "tool_end",
    data: { name: "view_cart", is_error: false, result: "{}", seconds: 0.2 },
  };
  expect(after(started).entries[1]).not.toHaveProperty("outcome");
  const { entries } = after(started, ended, token("Empty."));
  expect(entries).toHaveLength(3);
  expect(entries[1]).toMatchObject({ kind: "tool", outcome: { seconds: 0.2 } });
});

test("a preview can be confirmed until something changes", () => {
  const ready = after({ type: "preview", data: PREVIEW });
  expect(ready.toConfirm).toEqual({
    id: "first",
    total: 343,
    isSecond: false,
    checks: ["Veg"],
  });

  expect(
    chatReducer(ready, { type: "sent", text: "make it two" }).toConfirm,
  ).toBeUndefined();
  expect(
    chatReducer(ready, { type: "cart", cart: EMPTY_CART }).toConfirm,
  ).toBeUndefined();
  expect(
    after({ type: "preview", data: PREVIEW }, { type: "order", data: ORDER }),
  ).toMatchObject({
    toConfirm: undefined,
    cart: EMPTY_CART,
  });
});

test("a cart event before the preview does not cancel it", () => {
  const { toConfirm } = after(
    { type: "cart", data: CART },
    { type: "preview", data: PREVIEW },
  );
  expect(toConfirm?.id).toBe("first");
});

test("a large order asks again with a new confirmation", () => {
  const { toConfirm } = after(
    { type: "preview", data: PREVIEW },
    { type: "confirm_again", data: { confirmation_id: "second" } },
  );
  expect(toConfirm).toEqual({
    id: "second",
    total: 343,
    isSecond: true,
    checks: ["Veg"],
  });
});

test("a failure keeps the cart and can be retried", () => {
  const failed = after(
    { type: "cart", data: CART },
    { type: "error", data: { code: "LLM_UNAVAILABLE", message: "Busy" } },
    { type: "done", data: {} },
  );
  expect(failed.entries.at(-1)).toEqual({ kind: "error", text: "Busy" });
  expect(failed).toMatchObject({ cart: CART, isReplying: false });
});

test("delivery updates appear in the chat, and a new order only once", () => {
  const update = (status: string): ChatEvent => ({
    type: "order_update",
    data: {
      id: 1,
      status,
      order: { ...ORDER, restaurant_name: "Chaat Hub 1" },
    },
  });
  const placed: ChatEvent = { type: "order", data: ORDER };
  for (const events of [
    [placed, update("PLACED")],
    [update("PLACED"), placed],
  ]) {
    expect(
      after(...events).entries.filter(({ kind }) => kind === "order"),
    ).toHaveLength(1);
  }
  expect(after(update("OUT_FOR_DELIVERY")).entries.at(-1)).toEqual({
    kind: "status",
    status: expect.any(String),
    text: "Your order from Chaat Hub 1 was picked up and is on the way.",
  });
});

test("an order placed from another assistant also empties the cart", () => {
  const event: ChatEvent = {
    type: "order_update",
    data: { id: 1, status: "PLACED", order: ORDER },
  };
  expect(after({ type: "cart", data: CART }, event).cart).toBe(EMPTY_CART);
});

test("text continues after an update arrives in the middle of a reply", () => {
  const event: ChatEvent = {
    type: "order_update",
    data: { id: 1, status: "DELIVERED", order: ORDER },
  };
  const { entries } = after(token("One "), event, token("dosa"));
  expect(entries.map(({ kind }) => kind)).toEqual(["user", "genie", "status"]);
  expect(entries[1]).toMatchObject({ text: "One dosa" });
});

test("opening the page restores the chat without disturbing a new one", () => {
  const saved = {
    conversationId: "c1",
    entries: [{ kind: "user" as const, text: "hi" }],
  };
  const opened = { type: "opened" as const, cart: CART, saved };
  expect(chatReducer(newChat(), opened)).toMatchObject({
    ...saved,
    cart: CART,
  });

  const replying = after(token("One"));
  expect(chatReducer(replying, opened)).toBe(replying);
  const idle = { ...replying, isReplying: false };
  expect(chatReducer(idle, opened)).toMatchObject({
    entries: idle.entries,
    cart: CART,
  });
});

test("only a finished answer to the last message is read aloud", () => {
  const replying = after(token("One dosa."));
  expect(latestReply(replying)).toBeUndefined();
  const done = chatReducer(replying, {
    type: "received",
    events: [{ type: "done", data: {} }],
  });
  expect(latestReply(done)).toBe("One dosa.");
  expect(latestReply(newChat())).toBeUndefined();
});

test("checking the cart keeps a preview unless a friend changed something", () => {
  const ready = after(
    { type: "preview", data: PREVIEW },
    { type: "done", data: {} },
  );
  expect(chatReducer(ready, { type: "synced", cart: { ...CART } })).toBe(ready);
  const changed = chatReducer(ready, {
    type: "synced",
    cart: { ...CART, total: 629 },
  });
  expect(changed.toConfirm).toBeUndefined();
});

test("dishes to choose from follow the reply that offers them", () => {
  const dish = {
    dish_id: "D0001",
    name: "Dosa",
    restaurant_name: "Chaat Hub 1",
    price: 343,
    eta_minutes: 30,
  };
  const { entries } = after(token("A dosa?"), {
    type: "options",
    data: { dishes: [dish] },
  });
  expect(entries.slice(1)).toEqual([
    { kind: "genie", text: "A dosa?" },
    { kind: "options", dishes: [dish] },
  ]);
});

test("a new chat forgets the conversation and keeps the cart", () => {
  const chat = after(
    { type: "conversation", data: { id: "old" } },
    { type: "preview", data: PREVIEW },
    { type: "done", data: {} },
  );
  expect(chatReducer(chat, { type: "restarted" })).toEqual({
    ...newChat(),
    cart: CART,
  });
});

test("an order is celebrated once, and not again on coming back", () => {
  const ordered = after({ type: "order", data: ORDER });
  expect(ordered.celebrating).toBe(ORDER.id);
  const { conversationId, entries } = ordered;
  const saved = { conversationId, entries };
  const reopen = { type: "opened", cart: EMPTY_CART, saved } as const;
  const done = chatReducer(ordered, {
    type: "received",
    events: [{ type: "done", data: {} }],
  });
  expect(chatReducer(done, reopen).celebrating).toBeUndefined();
  expect(chatReducer(newChat(), reopen).celebrating).toBeUndefined();
});
