import type { components } from "./api-types";

export type Cart = components["schemas"]["CartView"];
export type CartLine = components["schemas"]["CartLine"];
export type Order = components["schemas"]["OrderView"];
export type Preview = components["schemas"]["Preview"];
export type DishChoice = components["schemas"]["SuggestedDish"] & {
  /** The past dish that it was picked for. */
  because_of?: string;
};
export type PlaceResult = components["schemas"]["PlaceResult"];

export type OrderUpdate = { id: number; status: string; order: Order };

type ToolStart = { name: string; arguments: Record<string, unknown> };
type ToolEnd = {
  name: string;
  is_error: boolean;
  result: string;
  seconds: number;
};

export type ChatEvent =
  | { type: "conversation"; data: { id: string } }
  | { type: "token"; data: { text: string } }
  | { type: "tool_start"; data: ToolStart }
  | { type: "tool_end"; data: ToolEnd }
  | { type: "options"; data: { dishes: DishChoice[] } }
  | { type: "cart"; data: Cart }
  | { type: "preview"; data: Preview }
  | { type: "confirm_again"; data: { confirmation_id: string } }
  | { type: "order"; data: Order }
  | { type: "order_update"; data: OrderUpdate }
  | { type: "error"; data: { code: string; message: string } }
  | { type: "done"; data: object };

export type ToolEntry = { kind: "tool"; call: ToolStart; outcome?: ToolEnd };
export type ChatEntry =
  | { kind: "user"; text: string }
  | { kind: "genie"; text: string }
  | { kind: "error"; text: string }
  | { kind: "status"; status?: string; text: string }
  | { kind: "order"; order: Order }
  | { kind: "options"; dishes: DishChoice[] }
  | ToolEntry;

export type Confirmation = {
  id: string;
  total: number;
  isSecond: boolean;
  /** Limits the order was found to respect. */
  checks: string[];
};

export type Chat = {
  conversationId?: string;
  entries: ChatEntry[];
  /** Missing until it has loaded. */
  cart?: Cart;
  toConfirm?: Confirmation;
  /** The id of an order placed just now. */
  celebrating?: string;
  isReplying: boolean;
};

export type SavedChat = Pick<Chat, "conversationId" | "entries">;

export type ChatAction =
  | { type: "sent"; text: string }
  | { type: "received"; events: ChatEvent[] }
  | { type: "cart"; cart: Cart }
  | { type: "synced"; cart: Cart }
  | { type: "opened"; cart: Cart; saved?: SavedChat }
  | { type: "restarted" };

const STATUS_TEXT: Record<string, string> = {
  ACCEPTED: "was accepted",
  PREPARING: "is being prepared",
  OUT_FOR_DELIVERY: "was picked up and is on the way",
  DELIVERED: "has been delivered. Enjoy",
  CANCELLED: "was cancelled",
};

export const EMPTY_CART: Cart = {
  restaurant: null,
  items: [],
  total: 0,
  eta_minutes: null,
  warnings: [],
};

export function newChat(): Chat {
  return { entries: [], isReplying: false };
}

export function chatReducer(chat: Chat, action: ChatAction): Chat {
  switch (action.type) {
    case "sent":
      return {
        ...chat,
        entries: [...chat.entries, { kind: "user", text: action.text }],
        toConfirm: undefined,
        isReplying: true,
      };
    case "received":
      return action.events.reduce(applyEvent, chat);
    case "cart":
      return { ...chat, cart: action.cart, toConfirm: undefined };
    case "synced": {
      const isSame = JSON.stringify(action.cart) === JSON.stringify(chat.cart);
      if (isSame || chat.isReplying) return chat;
      return { ...chat, cart: action.cart, toConfirm: undefined };
    }
    case "opened":
      if (chat.isReplying) return chat;
      return {
        ...chat,
        ...(chat.entries.length === 0 && action.saved),
        cart: action.cart,
        toConfirm: undefined,
        celebrating: undefined,
      };
    case "restarted":
      return { ...newChat(), cart: chat.cart };
  }
}

/** Genie's whole answer to the last message, once it is complete. */
export function latestReply({ entries, isReplying }: Chat): string | undefined {
  if (isReplying) return undefined;
  const question = entries.findLastIndex(({ kind }) => kind === "user");
  const texts = entries
    .slice(question + 1)
    .filter((entry) => entry.kind === "genie");
  return texts.map(({ text }) => text).join(" ") || undefined;
}

function applyEvent(chat: Chat, event: ChatEvent): Chat {
  switch (event.type) {
    case "conversation":
      return { ...chat, conversationId: event.data.id };
    case "token":
      return addText(chat, event.data.text);
    case "tool_start":
      return addEntry(chat, { kind: "tool", call: event.data });
    case "tool_end":
      return finishTool(chat, event.data);
    case "options":
      return addEntry(chat, { kind: "options", dishes: event.data.dishes });
    case "cart":
      return { ...chat, cart: event.data, toConfirm: undefined };
    case "preview": {
      const { cart, confirmation_id: id, checks } = event.data;
      return {
        ...chat,
        cart,
        toConfirm: { id, total: cart.total, isSecond: false, checks },
      };
    }
    case "confirm_again": {
      const id = event.data.confirmation_id;
      return {
        ...chat,
        toConfirm: {
          id,
          total: chat.cart?.total ?? 0,
          isSecond: true,
          checks: chat.toConfirm?.checks ?? [],
        },
      };
    }
    case "order":
      return addOrder(chat, event.data);
    case "order_update":
      return addUpdate(chat, event.data);
    case "error":
      return addEntry(chat, { kind: "error", text: event.data.message });
    case "done":
      return { ...chat, isReplying: false };
  }
}

function addEntry(chat: Chat, entry: ChatEntry): Chat {
  return { ...chat, entries: [...chat.entries, entry] };
}

function addOrder(chat: Chat, order: Order): Chat {
  const isShown = chat.entries.some(
    (entry) => entry.kind === "order" && entry.order.id === order.id,
  );
  return {
    ...(isShown ? chat : addEntry(chat, { kind: "order", order })),
    cart: EMPTY_CART,
    toConfirm: undefined,
    celebrating: order.id,
  };
}

function addUpdate(chat: Chat, { status, order }: OrderUpdate): Chat {
  if (status === "PLACED") return addOrder(chat, order);
  const text = `Your order from ${order.restaurant_name} ${STATUS_TEXT[status]}.`;
  return addEntry(chat, { kind: "status", status, text });
}

function addText(chat: Chat, text: string): Chat {
  return (
    changeLatest(chat, (entry) =>
      entry.kind === "genie"
        ? { ...entry, text: entry.text + text }
        : undefined,
    ) ?? addEntry(chat, { kind: "genie", text })
  );
}

function finishTool(chat: Chat, outcome: ToolEnd): Chat {
  return (
    changeLatest(chat, (entry) =>
      entry.kind === "tool" ? { ...entry, outcome } : undefined,
    ) ?? chat
  );
}

/** Changes the entry Genie is working on. Delivery updates may have arrived after it. */
function changeLatest(
  chat: Chat,
  change: (entry: ChatEntry) => ChatEntry | undefined,
) {
  const index = chat.entries.findLastIndex(({ kind }) => kind !== "status");
  const changed = index >= 0 && change(chat.entries[index]);
  return changed
    ? { ...chat, entries: chat.entries.with(index, changed) }
    : undefined;
}
