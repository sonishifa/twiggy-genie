import { expect, test } from "vitest";
import { readEvents } from "./sse";

function streamOf(...chunks: Uint8Array[]) {
  return new ReadableStream<Uint8Array>({
    start(controller) {
      chunks.forEach((chunk) => controller.enqueue(chunk));
      controller.close();
    },
  });
}

const TEXT =
  'event: token\ndata: {"text":"₹272\\n\\nfor you"}\n\n: keep-alive\n\nid: 7\nevent: done\ndata: {}\n\n';
const EVENTS = [
  { type: "token", data: { text: "₹272\n\nfor you" } },
  { type: "done", data: {}, id: "7" },
];

test("events survive being split at any byte", async () => {
  const bytes = new TextEncoder().encode(TEXT);
  for (let cut = 0; cut <= bytes.length; cut++) {
    const stream = streamOf(bytes.slice(0, cut), bytes.slice(cut));
    expect(await Array.fromAsync(readEvents(stream))).toEqual(EVENTS);
  }
});

test("an unfinished event is dropped", async () => {
  const stream = streamOf(new TextEncoder().encode('event: token\ndata: {"te'));
  expect(await Array.fromAsync(readEvents(stream))).toEqual([]);
});
