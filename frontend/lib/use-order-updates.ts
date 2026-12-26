import { useEffect, useEffectEvent, useRef } from "react";
import { ApiError, readError } from "./api";
import { BACKEND_URL } from "./backend";
import type { OrderUpdate } from "./chat";
import { readEvents, type ServerEvent } from "./sse";
import { getStreamToken } from "./stream-token";

const RECONNECT_AFTER = 3000;

type Handlers = {
  onUpdate: (update: OrderUpdate) => void;
  /** Called on each connection, as anything loaded earlier may already be out of date. */
  onConnect?: () => void;
};

/** Reports every status change, resuming where it stopped after a lost connection. */
export function useOrderUpdates({ onUpdate, onConnect }: Handlers) {
  const lastId = useRef<string>(undefined);
  const handleEvent = useEffectEvent((event: ServerEvent) => {
    lastId.current = event.id;
    if (event.type === "connected") onConnect?.();
    else onUpdate(event.data as OrderUpdate);
  });

  // Leaving the page stops this. The ref survives, so returning resumes from the last update.
  useEffect(() => {
    const page = new AbortController();
    followOrders(() => lastId.current, handleEvent, page.signal);
    return () => page.abort();
  }, []);
}

async function followOrders(
  lastId: () => string | undefined,
  onEvent: (event: ServerEvent) => void,
  signal: AbortSignal,
) {
  while (!signal.aborted) {
    try {
      const headers = new Headers({
        authorization: `Bearer ${await getStreamToken()}`,
      });
      const seen = lastId();
      if (seen) headers.set("last-event-id", seen);
      const response = await fetch(`${BACKEND_URL}/api/orders/events`, {
        headers,
        signal,
      });
      if (!response.ok) throw await readError(response);
      for await (const event of readEvents(response.body!)) onEvent(event);
    } catch (problem) {
      if (problem instanceof ApiError && problem.code === "UNAUTHENTICATED")
        return;
    }
    await new Promise((resolve) => setTimeout(resolve, RECONNECT_AFTER));
  }
}
