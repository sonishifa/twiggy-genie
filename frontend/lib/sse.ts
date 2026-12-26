export type ServerEvent = { type: string; data: unknown; id?: string };

/** Reads server-sent events, which can be split anywhere by the network. */
export async function* readEvents(
  stream: ReadableStream<Uint8Array>,
): AsyncGenerator<ServerEvent> {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let unread = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) return;
    unread += decoder.decode(value, { stream: true });
    const blocks = unread.split("\n\n");
    unread = blocks.pop()!;
    for (const block of blocks) {
      const event = parseEvent(block);
      if (event) yield event;
    }
  }
}

function parseEvent(block: string): ServerEvent | undefined {
  const fields = Object.fromEntries(
    block.split("\n").map((line) => {
      const colon = line.indexOf(": ");
      return [line.slice(0, colon), line.slice(colon + 2)];
    }),
  );
  if (!fields.event) return undefined;
  const event = { type: fields.event, data: JSON.parse(fields.data) };
  return fields.id ? { ...event, id: fields.id } : event;
}
