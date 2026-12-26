import { useEffect, useReducer } from "react";
import { api, ApiError } from "./api";
import {
  type Cart,
  type ChatEvent,
  chatReducer,
  newChat,
  type PlaceResult,
  type Preview,
  type SavedChat,
} from "./chat";
import { sendMessage } from "./send-message";
import { useAction } from "./use-action";
import { useOrderUpdates } from "./use-order-updates";

const STORAGE_KEY = "twiggy-chat";

/** The conversation with Genie and the cart they share. */
export function useChat() {
  const [chat, dispatch] = useReducer(chatReducer, undefined, newChat);
  const { error: cartError, isPending: isCartBusy, run } = useAction();
  const { conversationId, entries, isReplying } = chat;

  const receive = (...events: ChatEvent[]) =>
    dispatch({ type: "received", events });
  const loadCart = async () =>
    dispatch({ type: "cart", cart: await api<Cart>("cart") });

  useOrderUpdates({
    onUpdate: (data) => receive({ type: "order_update", data }),
  });

  // Also runs on returning to the page, as the cart may have changed elsewhere.
  useEffect(() => {
    run(async () => {
      const cart = await api<Cart>("cart");
      dispatch({ type: "opened", cart, saved: readSavedChat() });
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (isReplying || entries.length === 0) return;
    sessionStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ conversationId, entries }),
    );
  }, [conversationId, entries, isReplying]);

  async function send(text: string) {
    dispatch({ type: "sent", text });
    const show = batchPerFrame(receive);
    try {
      for await (const event of sendMessage(text, conversationId)) show(event);
    } catch (problem) {
      const message =
        problem instanceof ApiError
          ? problem.message
          : "Twiggy can't be reached. Please try again.";
      show({ type: "error", data: { code: "FAILED", message } });
      show({ type: "done", data: {} });
    }
  }

  const changeQuantity = (dishId: string, quantity: number) =>
    run(async () => {
      const cart = await api<Cart>(`cart/items/${dishId}`, {
        method: "PUT",
        body: { quantity },
      });
      dispatch({ type: "cart", cart });
    });

  const review = () =>
    run(async () => {
      const data = await api<Preview>("orders/preview", {
        method: "POST",
        body: {},
      });
      receive({ type: "preview", data });
    });

  const confirm = (confirmationId: string) =>
    run(async () => {
      try {
        const result = await api<PlaceResult>("orders", {
          method: "POST",
          body: { confirmation_id: confirmationId },
        });
        if (result.order) receive({ type: "order", data: result.order });
        else {
          const data = { confirmation_id: result.confirmation_id! };
          receive({ type: "confirm_again", data });
        }
      } catch (problem) {
        await loadCart();
        throw problem;
      }
    });

  return { chat, send, cartError, isCartBusy, changeQuantity, review, confirm };
}

/** Text arrives in many small pieces, so draw at most once per frame. */
function batchPerFrame(receive: (...events: ChatEvent[]) => void) {
  let waiting: ChatEvent[] = [];
  return (event: ChatEvent) => {
    waiting.push(event);
    if (waiting.length > 1) return;
    requestAnimationFrame(() => {
      receive(...waiting);
      waiting = [];
    });
  };
}

function readSavedChat(): SavedChat | undefined {
  const saved = sessionStorage.getItem(STORAGE_KEY);
  return saved ? JSON.parse(saved) : undefined;
}
