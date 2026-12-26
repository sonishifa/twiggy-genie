import { ApiError, readError } from "./api";
import { BACKEND_URL } from "./backend";
import type { ChatEvent } from "./chat";
import { readEvents } from "./sse";
import { getStreamToken } from "./stream-token";

export async function* sendMessage(message: string, conversationId?: string) {
  const token = await getStreamToken();
  const response = await fetch(`${BACKEND_URL}/api/chat`, {
    method: "POST",
    headers: {
      "content-type": "application/json",
      authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ message, conversation_id: conversationId }),
  });
  if (!response.ok) throw await readError(response);

  for await (const event of readEvents(response.body!)) {
    yield event as ChatEvent;
    if (event.type === "done") return;
  }
  throw new ApiError(
    "CONNECTION_LOST",
    "The connection was lost. Your cart is safe.",
  );
}
